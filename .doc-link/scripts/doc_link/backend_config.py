"""DLID 発行形式とシンボリックリンクの扱い（`.doc-link/config.json`）を読み書きする。"""

import json
from dataclasses import dataclass
from pathlib import Path

from . import state_store
from .markdown_reader import DEFAULT_DLID_FORMAT, DLID_FORMATS

CONFIG_NAME = "config.json"
KEY_DLID_FORMAT = "dlid_format"
KEY_SYMLINKS = "symlinks"

#: 書き込みの一時ファイルの置き場（`.doc-link/local/work/<skill>/`）を決める SKILL の名前
WRITE_SKILL = "config-backend"

SYMLINKS_SKIP = "skip"
SYMLINKS_FOLLOW = "follow"
SYMLINK_POLICIES = (SYMLINKS_SKIP, SYMLINKS_FOLLOW)
DEFAULT_SYMLINKS = SYMLINKS_SKIP

ALLOWED_KEYS = frozenset({KEY_DLID_FORMAT, KEY_SYMLINKS})


class BackendConfigError(Exception):
    """設定ファイルを受理できない。`errors` は自然文の配列。"""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass(frozen=True)
class BackendConfig:
    present: bool
    dlid_format: str = DEFAULT_DLID_FORMAT
    symlinks: str = DEFAULT_SYMLINKS
    keys: frozenset[str] = frozenset()


@dataclass(frozen=True)
class SaveResult:
    changed: bool
    present_before: bool
    previous_dlid_format: str
    dlid_format: str
    previous_symlinks: str
    symlinks: str


def config_path(project_root: str | Path) -> Path:
    return Path(project_root) / state_store.STATE_DIR_NAME / CONFIG_NAME


def load(project_root: str | Path) -> BackendConfig:
    """設定を読む。欠けたキーは既定値を使い、不正な設定は拒否する。"""
    path = config_path(project_root)
    shown = f"{state_store.STATE_DIR_NAME}/{CONFIG_NAME}"
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return BackendConfig(False)
    except OSError as exc:
        raise BackendConfigError([f"{shown} を読めない: {exc}"]) from exc
    try:
        data = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise BackendConfigError([f"{shown} が UTF-8 でない: {exc}"]) from exc
    except json.JSONDecodeError as exc:
        raise BackendConfigError(
            [
                f"{shown} が JSON として解釈できない（{exc.lineno} 行 {exc.colno} 列）: {exc.msg}"
            ]
        ) from exc
    if not isinstance(data, dict):
        raise BackendConfigError([f"{shown} は JSON のオブジェクトでなければならない"])
    unknown = sorted(set(data) - ALLOWED_KEYS)
    if unknown:
        raise BackendConfigError(
            [
                f"{shown} に定義に無いキーがある: {', '.join(unknown)}"
                f"（使えるキー: {', '.join(sorted(ALLOWED_KEYS))}）"
            ]
        )
    dlid_format = data.get(KEY_DLID_FORMAT, DEFAULT_DLID_FORMAT)
    symlinks = data.get(KEY_SYMLINKS, DEFAULT_SYMLINKS)
    for key, value, choices in (
        (KEY_DLID_FORMAT, dlid_format, DLID_FORMATS),
        (KEY_SYMLINKS, symlinks, SYMLINK_POLICIES),
    ):
        if not isinstance(value, str) or value not in choices:
            names = " か ".join(f'"{name}"' for name in choices)
            raise BackendConfigError([f"{shown} の {key} は {names} でなければならない"])
    return BackendConfig(True, dlid_format, symlinks, frozenset(data))


def save(
    project_root: str | Path,
    dlid_format: str | None = None,
    symlinks: str | None = None,
) -> SaveResult:
    """指定項目だけを変更し、受理できない設定や値が変わらない設定は書き換えない。"""
    if dlid_format is None and symlinks is None:
        raise ValueError("dlid_format または symlinks を指定してください")
    if dlid_format is not None and (
        not isinstance(dlid_format, str) or dlid_format not in DLID_FORMATS
    ):
        raise ValueError(f"定義されていない dlid_format: {dlid_format!r}")
    if symlinks is not None and symlinks not in SYMLINK_POLICIES:
        raise ValueError(f"定義されていない symlinks: {symlinks!r}")
    current = load(project_root)
    new_format = current.dlid_format if dlid_format is None else dlid_format
    new_symlinks = current.symlinks if symlinks is None else symlinks
    changed = new_format != current.dlid_format or new_symlinks != current.symlinks
    result = SaveResult(
        changed, current.present, current.dlid_format, new_format,
        current.symlinks, new_symlinks,
    )
    if not changed:
        return result
    values = {}
    if KEY_DLID_FORMAT in current.keys or new_format != current.dlid_format:
        values[KEY_DLID_FORMAT] = new_format
    if KEY_SYMLINKS in current.keys or new_symlinks != current.symlinks:
        values[KEY_SYMLINKS] = new_symlinks
    data = (json.dumps(values, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    try:
        state_store.write_if_changed(
            Path(project_root), WRITE_SKILL, config_path(project_root), data
        )
    except state_store.StateStoreError as exc:
        shown = f"{state_store.STATE_DIR_NAME}/{CONFIG_NAME}"
        raise BackendConfigError([f"{shown} を書き込めない: {exc}"]) from exc
    return result
