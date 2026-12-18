#!/usr/bin/env python3
"""共有 doc-db にある自プロジェクトの索引を管理する。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
import time
from contextlib import nullcontext
from pathlib import Path

from doc_db_mcp import Client, DocDbError
from doc_link import docdb_identity
from doc_link.file_lock import file_lock


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_EXTS = ".md,.markdown,.txt"
MODES = ("all", "rerank", "emb", "lex", "grep", "hybrid")


def emit(payload: dict, status: int = 0) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return status


def positive(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError as e:
        raise argparse.ArgumentTypeError("正の整数を指定してください") from e
    if not 1 <= value <= 2**31 - 1:
        raise argparse.ArgumentTypeError("1～2147483647 の整数を指定してください")
    return value


def nonblank(raw: str) -> str:
    if not raw.strip():
        raise argparse.ArgumentTypeError("空白のみの値は指定できません")
    return raw


def extensions(raw: str) -> set[str]:
    parts = raw.lower().split(",")
    if any(not re.fullmatch(r"\.?[\w+-]+", part) for part in parts):
        raise argparse.ArgumentTypeError("拡張子をコンマ区切りで指定してください（例: .md,.txt）")
    return {f".{part.lstrip('.')}" for part in parts}


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--project-root", type=Path, default=ROOT, help="プロジェクトルート")
    parser.add_argument("--timeout", type=positive, default=600, help="MCP リクエストのタイムアウト秒")
    sub = parser.add_subparsers(dest="family", required=True)
    generic = sub.add_parser("generic", help="汎用文書の操作", allow_abbrev=False)
    gen = generic.add_subparsers(dest="action", required=True)
    for action, help_text in (
        ("add", "指定文書を追加して同期する"),
        ("remove", "指定文書を登録から外して同期する（実ファイルは削除しない）"),
        ("resync", "既存 manifest の全体を再同期する"),
    ):
        command = gen.add_parser(action, help=help_text, allow_abbrev=False)
        if action in ("add", "remove"):
            command.add_argument("paths", nargs="+", type=nonblank, metavar="PATH")
        if action == "add":
            command.add_argument("--exts", type=extensions, default=DEFAULT_EXTS,
                                 help=f"ディレクトリの対象拡張子（既定: {DEFAULT_EXTS}）")
        command.add_argument("--start-only", action="store_true", help="受付後すぐに job_id を返す")
        command.add_argument("--wait", type=positive, default=600, help="完了待ちの上限秒")
    gen.add_parser("list", help="登録一覧を表示する（通信なし）", allow_abbrev=False)
    query = gen.add_parser("query", help="登録済み汎用文書を検索する", allow_abbrev=False)
    query.add_argument("--query", required=True, type=nonblank, metavar="TEXT")
    query.add_argument("--mode", choices=MODES, default="all")
    query.add_argument("--top-n", type=positive, default=20)
    query.add_argument("--literal", dest="literals", action="append", type=nonblank, default=[], metavar="TERM")
    query.add_argument("--fallback-term", action="append", type=nonblank, default=[], metavar="TERM",
                       help="簡易検索でのみ追加する関連語・類義語（繰り返し可）")
    status = gen.add_parser("sync-status", help="同期ジョブの現在の状態を取得する", allow_abbrev=False)
    status.add_argument("--job-id", required=True, type=nonblank)

    db = sub.add_parser("db", help="doc-db のインデックスと series の管理", allow_abbrev=False)
    manage = db.add_subparsers(dest="action", required=True)
    manage.add_parser("list", help="有効な KEY と series の一覧", allow_abbrev=False)
    manage.add_parser("trashed", help="ゴミ箱の KEY の一覧", allow_abbrev=False)
    for action, help_text in (("trash", "指定 KEY をゴミ箱に移す"), ("restore", "指定 KEY を復元する")):
        command = manage.add_parser(action, help=help_text, allow_abbrev=False)
        command.add_argument("--key", required=True, type=nonblank, metavar="KEY")
    delete = manage.add_parser("delete-series", help="指定 KEY 内の series を物理削除する", allow_abbrev=False)
    delete.add_argument("--key", required=True, action="append", type=nonblank, metavar="KEY",
                        help="db list に出る KEY（複数 KEY なら繰り返す）")
    delete.add_argument("--series", required=True, type=nonblank, metavar="SERIES",
                        help="db list に出る実際の series 名")
    return parser


def load_manifest(path: Path, key: str, series: str) -> tuple[list[Path], str | None] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    if not isinstance(data, dict) or data.get("key") != key or data.get("series") != series:
        raise ValueError(f"汎用 manifest の KEY または series が不正です: {path}")
    docs = data.get("documents")
    job = data.get("job_id")
    if (
        not isinstance(docs, list)
        or any(not isinstance(p, str) or "\0" in p or not Path(p).is_absolute() for p in docs)
        or (job is not None and (not isinstance(job, str) or not job.strip()))
    ):
        raise ValueError(f"汎用 manifest の documents または job_id が不正です: {path}")
    return sorted(set(map(Path, docs))), job


def save_manifest(path: Path, key: str, series: str, docs: list[Path], job_id: str) -> None:
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".generic-docs-", delete=False) as file:
            temp = Path(file.name)
            json.dump({"key": key, "series": series, "documents": list(map(str, docs)),
                       "job_id": job_id}, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temp.replace(path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def manifest_lock(path: Path):
    return file_lock(path.with_suffix(".lock"))


def existing_docs(docs: list[Path]) -> tuple[list[Path], int]:
    # PermissionError などは欠落とみなさない。同期による切り離しを防ぐ。
    existing = []
    for path in docs:
        try:
            if stat.S_ISREG(path.stat().st_mode):
                existing.append(path)
        except (FileNotFoundError, NotADirectoryError):
            continue
    return existing, len(docs) - len(existing)


def expand_paths(paths: list[str], exts: set[str], local: Path) -> set[Path]:
    result = set()
    local = local.resolve()
    for raw in paths:
        path = Path(raw).expanduser().resolve(strict=True)
        if path.is_relative_to(local):
            raise ValueError(f"文書ツールのローカル作業領域は登録できません: {raw}")
        if path.is_file():
            result.add(path)
        elif path.is_dir():
            # Path.rglob は権限エラーを無視する。部分収集を成功として扱わない。
            for directory, subdirs, filenames in os.walk(path, onerror=raise_error):
                subdirs[:] = [name for name in subdirs
                              if not (Path(directory) / name).resolve().is_relative_to(local)]
                for name in filenames:
                    file = Path(directory) / name
                    if file.suffix.lower() in exts and file.is_file():
                        resolved = file.resolve()
                        if not resolved.is_relative_to(local):
                            result.add(resolved)
        else:
            raise ValueError(f"ファイルまたはディレクトリを指定してください: {raw}")
    if not result:
        raise ValueError("指定したパスに対象ファイルがありません")
    return result


def raise_error(error: OSError) -> None:
    raise error


def sync_status(client: Client, job_id: str) -> dict:
    status = client.call("get_sync_status", {"job_id": job_id})
    if status.get("status") not in ("running", "done", "failed"):
        raise DocDbError("get_sync_status の status が不正です")
    if type(status.get("failed")) is not int or status["failed"] < 0:
        raise DocDbError("get_sync_status の failed が不正です")
    return {**status, "job_id": job_id}


def sync_exit(status: dict) -> int:
    return 4 if status["status"] in ("failed", "timeout") or (
        status["status"] == "done" and (
            status["failed"] > 0 or status.get("document_errors") or status.get("errors")
        )
    ) else 0


def ensure_idle(client: Client, job_id: str | None) -> None:
    if job_id is None:
        return
    try:
        status = sync_status(client, job_id)
    except DocDbError as e:
        # 0.5.2 は再起動またはジョブ履歴の失効後、invalid_params を返す。
        if e.code == -32602 and "job_id が見つかりません" in str(e):
            return
        raise
    if status["status"] == "running":
        raise DocDbError(f"汎用文書の同期ジョブが進行中です: {job_id}", "SYNC_IN_PROGRESS")


def generic_write(args: argparse.Namespace, path: Path, key: str, series: str) -> int:
    extra: dict = {}
    with manifest_lock(path):
        manifest = load_manifest(path, key, series)
        docs, previous_job = manifest or ([], None)
        if args.action == "add":
            added = expand_paths(args.paths, args.exts, path.parent) - set(docs)
            extra["added"] = len(added)
            docs = sorted(set(docs) | added)
        elif args.action == "remove":
            targets = [Path(p).expanduser().resolve() for p in args.paths]
            remaining = set(docs)
            unknown = []
            for target in targets:
                # 消えたディレクトリも、登録パスの親なら除去対象にする。
                matches = {p for p in docs if p == target or target in p.parents}
                if not matches:
                    unknown.append(str(target))
                remaining -= matches
            if len(docs) == len(remaining):
                raise ValueError("指定したパスは manifest に登録されていません")
            extra["removed"] = len(docs) - len(remaining)
            if unknown:
                extra["unknown_paths"] = unknown
            docs = sorted(remaining)
        elif manifest is None:
            return emit({"status": "unregistered", "key": key, "series": series, "total": 0})

        docs, extra["pruned"] = existing_docs(docs)
        client = Client(args.timeout)
        ensure_idle(client, previous_job)
        submission = client.call("sync_documents", {
            "key": key, "series": series,
            "documents": [{"path": str(p), "local_path": str(p)} for p in docs],
        })
        job_id = submission.get("job_id")
        if not isinstance(job_id, str) or not job_id.strip():
            raise DocDbError("sync_documents の応答に job_id がありません")
        summary = {"key": key, "series": series, "total": len(docs), "job_id": job_id, **extra}
        try:
            save_manifest(path, key, series, docs, job_id)
        except OSError as e:
            return emit({**summary, "status": "manifest_write_failed", "error": str(e)}, 4)
    if args.start_only:
        return emit({**summary, "status": "accepted"})

    print(f"doc-db 同期受付: job_id={job_id}, total={len(docs)}", file=sys.stderr)
    deadline = time.monotonic() + args.wait
    last_progress = None
    while True:
        client.timeout = min(args.timeout, max(0.01, deadline - time.monotonic()))
        try:
            status = sync_status(client, job_id)
        except DocDbError as e:
            return emit({**summary, "status": "status_failed", "error": str(e), "code": e.code}, 4)
        if status["status"] != "running":
            return emit({**status, **summary}, sync_exit(status))
        progress = (status.get("processed"), status.get("skipped"), status["failed"])
        if progress != last_progress:
            print(f"  processed={progress[0]} skipped={progress[1]} failed={progress[2]}", file=sys.stderr)
            last_progress = progress
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return emit({**status, **summary, "status": "timeout"}, 4)
        time.sleep(min(2, remaining))
        if time.monotonic() >= deadline:
            return emit({**status, **summary, "status": "timeout"}, 4)


def indexes(client: Client, *, trash: bool = False) -> dict:
    result = client.call("list_trashed_indexes" if trash else "list_indexes", {})
    items = result.get("indexes")
    if not isinstance(items, list) or any(
        not isinstance(item, dict) or not isinstance(item.get("key"), str)
        or (not trash and item.get("series") is not None and (
            not isinstance(item.get("series"), list)
            or any(not isinstance(series, str) for series in item["series"])
        ))
        for item in items
    ):
        raise DocDbError("doc-db の KEY 一覧の形式が不正です")
    return result


def fallback(args: argparse.Namespace, docs: list[Path], error: DocDbError) -> dict:
    # 呼び出し側は、文脈に応じた日英対訳・略語などを --fallback-term で補える。
    quotes = re.findall(r'「([^」]+)」|『([^』]+)』|"([^"]+)"|“([^”]+)”|`([^`]+)`', args.query)
    terms = sorted({
        term.casefold().strip() for term in [
            *re.findall(r"\w[\w./+-]*", args.query),
            *(term for quote in quotes for term in quote if term),
            *args.literals, *args.fallback_term,
        ] if term.strip()
    })
    warnings = [f"doc-db 検索に失敗したため、manifest の文書に対する簡易検索に切り替えました: {error}"]
    results = []
    for path in docs:
        try:
            text = path.read_text(encoding="utf-8").casefold()
        except (OSError, UnicodeError) as e:
            warnings.append(f"文書を検索できませんでした: {path}: {e}")
            continue
        hits = {term: count for term in terms if (count := text.count(term))}
        if hits:
            results.append({"path": str(path), "matched_terms": list(hits), "match_count": sum(hits.values())})
    results.sort(key=lambda hit: (-len(hit["matched_terms"]), -hit["match_count"], hit["path"]))
    return {"backend": "grep", "results": results, "warnings": warnings}


def generic_query(args: argparse.Namespace, key: str, series: str, docs: list[Path], missing: int) -> int:
    summary = {"key": key, "series": series, "missing": missing}
    if not docs:
        return emit({**summary, "status": "empty", "backend": None, "results": []})
    try:
        client = Client(args.timeout)
    except DocDbError as e:
        if e.code != "PORT_UNAVAILABLE":
            raise
        return emit({**summary, "status": "ok", **fallback(args, docs, e)})
    try:
        available = {item["key"]: item.get("series") or [] for item in indexes(client)["indexes"]}
        if key not in available and any(
            item["key"] == key for item in indexes(client, trash=True)["indexes"]
        ):
            raise DocDbError("汎用 KEY はゴミ箱にあります。復元してから検索してください", "KEY_TRASHED")
        if series not in available.get(key, []):
            raise DocDbError("汎用索引が未同期です。generic resync を実行してください", "SERIES_NOT_FOUND")
        parameters = {
            "key": key, "series": series, "query": args.query, "mode": args.mode, "top_n": args.top_n,
        }
        if args.literals:
            parameters["literals"] = args.literals
        result = client.call("query", parameters)
        if not isinstance(result.get("results"), list):
            raise DocDbError("doc-db の検索結果の形式が不正です")
    except DocDbError as e:
        if e.code in ("KEY_NOT_FOUND", "KEY_TRASHED", "SERIES_NOT_FOUND", -31001, -31002):
            return emit({**summary, "status": "not_indexed", "backend": "doc-db",
                         "code": e.code, "error": str(e)}, 3)
        return emit({**summary, "status": "ok", **fallback(args, docs, e)})
    return emit({**result, **summary, "status": "ok", "backend": "doc-db"})


def manifest_for(root: Path, key: str, series: str) -> Path:
    digest = hashlib.sha256(f"{key}\0{series}".encode()).hexdigest()
    return root / ".doc-link/local" / f"generic-docs-{digest}.json"


def generic(args: argparse.Namespace, root: Path) -> int:
    key = docdb_identity.generic_key_for(root)
    series = docdb_identity.series_for(root)
    path = manifest_for(root, key, series)
    if args.action in ("add", "remove", "resync"):
        return generic_write(args, path, key, series)
    if args.action == "sync-status":
        _, job = load_manifest(path, key, series) or ([], None)
        if not job or job != args.job_id:
            raise ValueError("このブランチの登録一覧にないジョブです")
        status = sync_status(Client(args.timeout), args.job_id)
        return emit(status, sync_exit(status))
    docs, _ = load_manifest(path, key, series) or ([], None)
    live, missing = existing_docs(docs)
    if args.action == "list":
        return emit({"status": "ok", "key": key, "series": series, "count": len(docs),
                     "documents": list(map(str, docs)), "missing": missing})
    return generic_query(args, key, series, live, missing)


def manage(args: argparse.Namespace, root: Path) -> int:
    generic_key = docdb_identity.generic_key_for(root)
    prefix = docdb_identity.key_prefix(root)

    def owned(key):
        return key == generic_key or (key.startswith(prefix) and len(key) > len(prefix))

    action = args.action
    client = Client(args.timeout)
    if action in ("list", "trashed"):
        result = indexes(client, trash=action == "trashed")
        return emit({**result, "indexes": [item for item in result["indexes"] if owned(item["key"])]})
    keys = list(dict.fromkeys(args.key)) if action == "delete-series" else [args.key]
    foreign = [key for key in keys if not owned(key)]
    if foreign:
        return emit({"status": "foreign_key", "keys": foreign}, 1)
    series = args.series if action == "delete-series" else None
    if generic_key in keys:
        series = series or docdb_identity.series_for(root)
        manifest_path = manifest_for(root, generic_key, series)
        lock = manifest_lock(manifest_path)
    else:
        lock = nullcontext()
    with lock:
        if generic_key in keys:
            _, pending = load_manifest(manifest_path, generic_key, series) or ([], None)
            ensure_idle(client, pending)
        available = {item["key"]: item for item in indexes(client, trash=action == "restore")["indexes"]
                     if owned(item["key"])}
        unknown = [key for key in keys if key not in available]
        if unknown:
            return emit({"status": "unknown_key", "keys": unknown, "available_keys": sorted(available)}, 1)
        if action != "delete-series":
            method = "trash_index" if action == "trash" else "restore_index"
            return emit(client.call(method, {"key": keys[0]}))

        results = []
        failures = 0
        successes = 0
        for key in keys:
            series = available[key].get("series") or []
            if args.series not in series:
                results.append({"key": key, "status": "not_present", "available_series": series})
                continue
            try:
                result = client.call("delete_series", {"key": key, "series": args.series})
                results.append({**result, "key": key, "status": "deleted"})
                successes += 1
            except DocDbError as e:
                failures += 1
                results.append({"key": key, "status": "error", "error": str(e), "code": e.code})
        status = ("partial_failure" if successes else "error") if failures else (
            "ok" if successes else "no_op"
        )
        return emit({"status": status, "series": args.series, "results": results}, 1 if failures else 0)


def main() -> int:
    args = create_parser().parse_args()
    try:
        root = args.project_root.expanduser().resolve(strict=True)
        if not root.is_dir():
            raise ValueError("--project-root は既存ディレクトリを指定してください")
        return (generic if args.family == "generic" else manage)(args, root)
    except (DocDbError, OSError, ValueError) as e:
        return emit({"status": "error", "error": str(e), "code": getattr(e, "code", None)}, 1)


if __name__ == "__main__":
    sys.exit(main())
