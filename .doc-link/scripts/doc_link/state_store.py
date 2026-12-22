"""文書 ID ごとの機械索引、文書スコープ、作業ファイルの永続化。"""

import json
import os
import re
import tempfile
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

STATE_DIR_NAME = ".doc-link"
DOCUMENTS_DIR_NAME = "documents"
SCOPES_DIR_NAME = "scopes"
FILE_SUFFIX = ".json"
TEMP_ROOT = (STATE_DIR_NAME, "local", "work")

MAX_ENCODED_NAME_BYTES = 200
_SAFE_BYTES = frozenset(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-")
_SKILL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
_ENCODED_NAME = re.compile(r"(?:[A-Za-z0-9_-]|%[0-9A-F]{2})+")

KIND_MISSING = "missing"
KIND_UNREADABLE = "unreadable"
KIND_CORRUPT = "corrupt"
KIND_INVALID = "invalid"
KIND_WRITE = "write"
KIND_LEGACY = "legacy"


class StateStoreError(Exception):
    def __init__(self, kind: str, message: str, path: Path | None = None):
        super().__init__(message)
        self.kind = kind
        self.path = path


def encode_name(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise StateStoreError(KIND_INVALID, "ID・キーは空でない文字列でなければならない")
    try:
        raw = value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise StateStoreError(KIND_INVALID, f"ID・キーを UTF-8 にできない: {exc}") from exc
    encoded = "".join(chr(byte) if byte in _SAFE_BYTES else f"%{byte:02X}" for byte in raw)
    if len(encoded) > MAX_ENCODED_NAME_BYTES:
        raise StateStoreError(KIND_INVALID, f"ID・キーが長すぎる（符号化後 {MAX_ENCODED_NAME_BYTES} バイトまで）")
    return encoded


def decode_name(encoded: str) -> str:
    if len(encoded) > MAX_ENCODED_NAME_BYTES or _ENCODED_NAME.fullmatch(encoded) is None:
        raise StateStoreError(KIND_CORRUPT, f"符号化の形でないファイル名: {encoded}")
    try:
        value = unquote(encoded, errors="strict")
    except UnicodeDecodeError as exc:
        raise StateStoreError(KIND_CORRUPT, f"UTF-8 でないファイル名: {encoded}") from exc
    if encode_name(value) != encoded:
        raise StateStoreError(KIND_CORRUPT, f"正規の符号化でないファイル名: {encoded}")
    return value


def _record_path(root: Path, directory: str, name: str) -> Path:
    return Path(root) / STATE_DIR_NAME / directory / f"{encode_name(name)}{FILE_SUFFIX}"


def dlid_record_path(project_root: Path, doc_link_id: str) -> Path:
    return _record_path(project_root, DOCUMENTS_DIR_NAME, doc_link_id)


def document_scope_path(project_root: Path, key: str) -> Path:
    return _record_path(project_root, SCOPES_DIR_NAME, key)


def _is_str(value) -> bool:
    return isinstance(value, str)


def _is_opt_str(value) -> bool:
    return value is None or _is_str(value)


def _is_path(value) -> bool:
    if not _is_str(value) or not value or "\0" in value or "\\" in value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts and path.as_posix() == value and value != "."


def _is_position(value) -> bool:
    return type(value) is int and value >= 0


def _is_str_list(value) -> bool:
    return isinstance(value, list) and all(_is_str(item) for item in value)


_RECORD_FIELDS = {
    "doc_link_id": _is_str,
    "path": _is_path,
    "indexed_hash": _is_opt_str,
    "sections": lambda value: isinstance(value, list),
    "references": lambda value: isinstance(value, list),
    "last_check": lambda value: value is None or isinstance(value, dict),
}
_SECTION_FIELDS = {
    "section_id": _is_str,
    "heading": _is_str,
    "position": _is_position,
    "content_hash": _is_str,
}
_REFERENCE_FIELDS = {
    "source_section_id": _is_opt_str,
    "position": _is_position,
    "target_doc_id": _is_str,
    "target_section_id": _is_opt_str,
    "recorded_path": _is_str,
    "kind": _is_str,
    "check": lambda value: isinstance(value, dict),
}
_CHECK_FIELDS = {"scope": _is_str, "result": _is_str, "found_path": _is_opt_str}
_LAST_CHECK_FIELDS = {"result": lambda value: value in ("success", "failure", "unprocessed")}
_SCOPE_FIELDS = {"key": _is_str, "paths": _is_str_list, "dirs": _is_str_list, "exclude": _is_str_list}


def _check_fields(value, fields: dict, label: str) -> None:
    if not isinstance(value, dict):
        raise StateStoreError(KIND_CORRUPT, f"{label} がオブジェクトでない")
    missing, extra = sorted(fields.keys() - value.keys()), sorted(value.keys() - fields.keys())
    if missing or extra:
        raise StateStoreError(
            KIND_CORRUPT, f"{label} のフィールドが定義と合わない（不足: {missing}、定義外: {extra}）"
        )
    for name, check in fields.items():
        if not check(value[name]):
            raise StateStoreError(KIND_CORRUPT, f"{label} の {name} の型・値が不正")


def validate_dlid_record(record) -> None:
    _check_fields(record, _RECORD_FIELDS, "DLID 索引の記録")
    for section in record["sections"]:
        _check_fields(section, _SECTION_FIELDS, "セクションの記録")
    for entry in record["references"]:
        _check_fields(entry, _REFERENCE_FIELDS, "参照の記録")
        _check_fields(entry["check"], _CHECK_FIELDS, "参照検査の記録")
    if record["last_check"] is not None:
        _check_fields(record["last_check"], _LAST_CHECK_FIELDS, "最終検査の記録")


def validate_document_scope(scope) -> None:
    _check_fields(scope, _SCOPE_FIELDS, "文書スコープ")
    if not scope["key"]:
        raise StateStoreError(KIND_CORRUPT, "文書スコープの key が空である")


def serialize(value) -> bytes:
    try:
        return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise StateStoreError(KIND_INVALID, f"JSON にできない内容: {exc}") from exc


def _sorted_records(entries: list) -> list:
    return sorted(entries, key=lambda value: json.dumps(value, ensure_ascii=False, sort_keys=True))


def write_if_changed(project_root: Path, skill: str, target: Path, data: bytes) -> bool:
    """内容が変わった場合だけ、一時ファイルから原子的に置き換える。"""
    if not isinstance(skill, str) or _SKILL_NAME.fullmatch(skill) is None:
        raise StateStoreError(KIND_INVALID, f"skill 名が不正: {skill!r}")
    temp_dir = Path(project_root).joinpath(*TEMP_ROOT, skill)
    temp_path = None
    try:
        try:
            if target.read_bytes() == data:
                return False
        except FileNotFoundError:
            pass
        temp_dir.mkdir(parents=True, exist_ok=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        descriptor, name = tempfile.mkstemp(dir=temp_dir, prefix="state_", suffix=".tmp")
        temp_path = Path(name)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_path, target)
        temp_path = None
    except OSError as exc:
        raise StateStoreError(KIND_WRITE, f"書き込み・置き換えに失敗した: {exc}", target) from exc
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    return True


def _read_identified(path: Path, field: str, expected: str) -> dict:
    try:
        raw = path.read_bytes()
    except FileNotFoundError as exc:
        raise StateStoreError(KIND_MISSING, f"ファイルが無い: {path}", path) from exc
    except OSError as exc:
        raise StateStoreError(KIND_UNREADABLE, f"ファイルを読めない: {path}: {exc}", path) from exc
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise StateStoreError(KIND_CORRUPT, f"UTF-8 の JSON として読めない: {path}: {exc}", path) from exc
    if not isinstance(value, dict) or value.get(field) != expected:
        raise StateStoreError(KIND_CORRUPT, f"{field} がファイル名の値 {expected!r} と一致しない", path)
    return value


def _validate_at_path(validate, value, path, *, kind=KIND_CORRUPT) -> None:
    try:
        validate(value)
    except StateStoreError as exc:
        raise StateStoreError(kind, str(exc), path) from exc


def _check_existing_identity(path: Path, field: str, expected: str) -> None:
    try:
        _read_identified(path, field, expected)
    except StateStoreError as exc:
        if exc.kind != KIND_MISSING:
            raise


def load_dlid_record(project_root: Path, doc_link_id: str) -> dict:
    path = dlid_record_path(project_root, doc_link_id)
    record = _read_identified(path, "doc_link_id", doc_link_id)
    # 旧形式の機械的な事実も引き継がず、現物の再構築に必要な「未索引」として区別する。
    if "indexed_hash" not in record and {"applied_hash", "content_hash", "title", "path"} <= record.keys():
        raise StateStoreError(KIND_LEGACY, "旧形式の文書記録は現物から再構築してください", path)
    _validate_at_path(validate_dlid_record, record, path)
    return record


def save_dlid_record(project_root: Path, skill: str, record: dict) -> bool:
    _validate_at_path(validate_dlid_record, record, None, kind=KIND_INVALID)
    doc_link_id = record["doc_link_id"]
    path = dlid_record_path(project_root, doc_link_id)
    _check_existing_identity(path, "doc_link_id", doc_link_id)
    normalized = {
        **record,
        "sections": _sorted_records(record["sections"]),
        "references": _sorted_records(record["references"]),
    }
    return write_if_changed(project_root, skill, path, serialize(normalized))


def _list_ids(directory: Path) -> list[str]:
    try:
        names = sorted(entry.name for entry in directory.iterdir())
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise StateStoreError(KIND_UNREADABLE, f"ディレクトリを読めない: {directory}: {exc}", directory) from exc
    return [decode_name(name[:-len(FILE_SUFFIX)]) for name in names if name.endswith(FILE_SUFFIX)]


def list_dlid_ids(project_root: Path) -> list[str]:
    return _list_ids(Path(project_root) / STATE_DIR_NAME / DOCUMENTS_DIR_NAME)


def load_all_dlid_records(project_root: Path) -> list[dict]:
    records = []
    for doc_link_id in list_dlid_ids(project_root):
        try:
            records.append(load_dlid_record(project_root, doc_link_id))
        except StateStoreError as exc:
            if exc.kind != KIND_LEGACY:
                raise
    return records


def _normalize_scope(scope: dict) -> dict:
    return {"key": scope["key"], **{key: sorted(set(scope[key])) for key in ("paths", "dirs", "exclude")}}


def save_document_scope(project_root: Path, skill: str, scope: dict) -> bool:
    _validate_at_path(validate_document_scope, scope, None, kind=KIND_INVALID)
    path = document_scope_path(project_root, scope["key"])
    _check_existing_identity(path, "key", scope["key"])
    return write_if_changed(project_root, skill, path, serialize(_normalize_scope(scope)))


def load_document_scope(project_root: Path, key: str) -> dict:
    path = document_scope_path(project_root, key)
    scope = _read_identified(path, "key", key)
    _validate_at_path(validate_document_scope, scope, path)
    return _normalize_scope(scope)


def list_scope_keys(project_root: Path) -> list[str]:
    return _list_ids(Path(project_root) / STATE_DIR_NAME / SCOPES_DIR_NAME)
