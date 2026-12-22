"""機械索引に記録された文書・節の DLID を、対象範囲の現物で解決する。"""

import argparse
import os
import sys
from pathlib import Path

from .. import script_output, state_store, target_spec
from ..content_hash import title_value
from ..markdown_reader import is_dlid, read_document

STATUS_RESOLVED = "resolved"
STATUS_NOT_AT_PATH = "not_at_recorded_path"
STATUS_NO_RECORD = "no_record"
HASH_RECORDED = "recorded"
HASH_UNAVAILABLE = "unavailable"
HASH_DIFFERS = "differs"


def _not_at_path(dlid: str, kind: str, paths) -> dict:
    return {
        "dlid": dlid, "kind": kind, "status": STATUS_NOT_AT_PATH,
        "recorded_paths": list(dict.fromkeys(paths)),
    }


def _hash_fields(hashes: set[str | None]) -> dict:
    if len(hashes) > 1:
        return {"content_hash": None, "content_hash_state": HASH_DIFFERS}
    value = next(iter(hashes), None)
    return {
        "content_hash": title_value(value) if value else None,
        "content_hash_state": HASH_RECORDED if value else HASH_UNAVAILABLE,
    }


def resolve(root: Path, dlids: list[str], files: set[str]) -> dict:
    """範囲にある記録済みのパスだけを読んで照合する。ハッシュは索引の値を返す。"""
    root = root.resolve()
    parsed = {}
    section_records = None

    def read_at(path: str):
        if path not in files:
            return None
        if path not in parsed:
            parsed[path] = None
            try:
                target = (root / path).resolve()
                if target.is_relative_to(root):
                    parsed[path] = read_document(target.read_bytes().decode("utf-8"))
            except (OSError, ValueError, RuntimeError):
                pass
        return parsed[path]

    results = []
    for dlid in dict.fromkeys(dlids):
        try:
            direct = state_store.load_dlid_record(root, dlid)
        except state_store.StateStoreError as exc:
            if exc.kind not in (state_store.KIND_MISSING, state_store.KIND_LEGACY):
                raise
        else:
            path = direct["path"]
            document = read_at(path)
            if document is None or document.frontmatter.doc_link_id != dlid:
                results.append(_not_at_path(dlid, "document", [path]))
            else:
                results.append({
                    "dlid": dlid, "kind": "document", "status": STATUS_RESOLVED, "path": path,
                    **_hash_fields({direct["indexed_hash"]}),
                })
            continue

        if section_records is None:
            section_records = {}
            for record in state_store.load_all_dlid_records(root):
                for section in record["sections"]:
                    owners = section_records.setdefault(section["section_id"], {})
                    owner = owners.setdefault(record["doc_link_id"], (record["path"], set()))
                    owner[1].add(section["content_hash"])
        candidates = section_records.get(dlid, {})
        for owner_id, (path, hashes) in candidates.items():
            document = read_at(path)
            if document is None or document.frontmatter.doc_link_id != owner_id:
                continue
            heading = next((heading for heading in document.headings if heading.section_id == dlid), None)
            if heading is not None:
                results.append({
                    "dlid": dlid, "kind": "section", "status": STATUS_RESOLVED, "path": path,
                    "heading": heading.text, "anchor": heading.anchor, **_hash_fields(hashes),
                })
                break
        else:
            if candidates:
                results.append(_not_at_path(dlid, "section", (path for path, _ in candidates.values())))
            else:
                results.append({"dlid": dlid, "kind": None, "status": STATUS_NO_RECORD})
    return {"results": results}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=os.getcwd())
    target_spec.add_target_arguments(parser)
    parser.add_argument("dlids", nargs="*", metavar="DLID")
    return parser


def execute(args: argparse.Namespace) -> int:
    root = Path(os.path.abspath(args.project_root))
    try:
        spec = target_spec.parse_namespace(args, root)
    except target_spec.TargetSpecError as exc:
        return script_output.emit_error(exc.errors)
    return execute_scoped(root, args.dlids, [spec])


def execute_scoped(root: Path, dlids: list[str], scopes: list[target_spec.TargetSpec]) -> int:
    if not dlids:
        return script_output.emit_error(["[DLID]が 1 つも渡されていない"])
    if not scopes:
        return script_output.emit_error(["対象指定がない"])
    invalid = [value for value in dlids if not is_dlid(value)]
    if invalid:
        return script_output.emit_error([f"[DLID]として認識できない値: {value!r}" for value in invalid])
    files = set()
    try:
        for spec in scopes:
            expansion = target_spec.expand(spec, root)
            unreadable = [
                f"ディレクトリを読めない: {problem.path}"
                for problem in expansion.problems if problem.reason == target_spec.PROBLEM_UNREADABLE
            ]
            if unreadable:
                return script_output.emit_error(unreadable)
            files.update(expansion.files)
        return script_output.emit_result(resolve(root, dlids, files))
    except state_store.StateStoreError as exc:
        target = "" if exc.path is None else f"（対象: {exc.path}）"
        return script_output.emit_error([f"管理状態を読めない: kind={exc.kind}{target}: {exc}"])
    except OSError as exc:
        return script_output.emit_error([f"対象指定を展開できない: {exc}"])


def main(argv: list[str] | None = None) -> int:
    return execute(build_parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
