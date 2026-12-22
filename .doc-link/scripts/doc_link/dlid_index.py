"""現物と参照検査から、文書 ID ごとの機械索引を構築する。"""

import posixpath
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

from . import scope_registry, state_store
from .clock import utc_now
from .dlid_change import ChangeFailure, ChangeSet, compare, reference_path
from .reference_check import (
    KIND_SECTION,
    STATUS_ABSENT,
    STATUS_MATCH,
    STATUS_UNRESOLVED,
    DirectoryScanner,
    build_index,
    check_reference,
    relocate,
)
from .references import extract_from_document
from .target_spec import TargetSpec

STAGE_CHANGES = "change_set"
STAGE_REFERENCES = "reference_check"
STAGE_PUBLISH = "publish"


@dataclass(frozen=True)
class IndexProblem:
    doc_link_id: str | None
    path: str | None
    field: str | None
    cause: str

    def to_dict(self) -> dict:
        return asdict(self)


class BuildFailure(Exception):
    def __init__(self, stage: str, problems: Sequence[IndexProblem]):
        self.stage = stage
        self.problems = tuple(problems)
        super().__init__(f"{stage}: " + "; ".join(p.cause for p in problems))


@dataclass(frozen=True)
class BuildResult:
    changes: ChangeSet
    reference_summary: dict[str, int]
    reference_findings: list[dict]
    written: bool
    warnings: tuple[str, ...]
    scope_changed: dict | None


def recorded_path(project_root: str | Path, doc_link_id: str) -> str | None:
    try:
        return state_store.load_dlid_record(Path(project_root), doc_link_id)["path"]
    except state_store.StateStoreError as exc:
        if exc.kind not in (state_store.KIND_MISSING, state_store.KIND_LEGACY):
            raise
        return None


def record_path(project_root: str | Path, skill: str, doc_link_id: str, path: str) -> bool:
    """移動時はパスだけを保存し、既存の確定事実があれば保持する。"""
    root = Path(project_root)
    try:
        record = state_store.load_dlid_record(root, doc_link_id)
    except state_store.StateStoreError as exc:
        if exc.kind not in (state_store.KIND_MISSING, state_store.KIND_LEGACY):
            raise
        record = {
            "doc_link_id": doc_link_id,
            "indexed_hash": None,
            "sections": [],
            "references": [],
            "last_check": None,
        }
    return state_store.save_dlid_record(root, skill, {**record, "path": path})


def _reference_entry(position, result, owners, scanner):
    reference = result.reference
    kind = result.target_kind or "unknown"
    section_id = reference.dlid if kind == KIND_SECTION else None
    owner = reference.dlid
    if section_id is not None and result.current_path is not None:
        owner = owners.get(result.current_path)
        if owner is None:
            directory = posixpath.dirname(result.current_path) or "."
            target = scanner.scan(directory).documents.get(result.current_path)
            owner = target.doc_id if target is not None else None
    return {
        "source_section_id": None,
        "position": position,
        "target_doc_id": owner or reference.dlid,
        "target_section_id": section_id,
        "recorded_path": reference_path(reference),
        "kind": kind,
        "check": {"scope": result.directory or "", "result": result.status, "found_path": result.current_path},
    }


def _check_references(root: Path, read_files: Sequence[str], current: dict):
    scanner = DirectoryScanner(root, read_files)
    now = utc_now()
    checked = {
        doc_id: [
            check_reference(root, path, reference, checked_at=now, scanner=scanner)
            for reference in extract_from_document(document)
        ]
        for doc_id, (path, document, _) in current.items()
    }
    if any(result.status == STATUS_ABSENT for results in checked.values() for result in results):
        index = build_index(root, read_files)
        checked = {
            doc_id: [relocate(result, index) for result in results]
            for doc_id, results in checked.items()
        }
    return checked, scanner


def build(
    project_root: str | Path, skill: str, spec: TargetSpec, files: Sequence[str]
) -> BuildResult:
    """対象の事実を文書ごとに保存し、成功後に文書スコープを記録する。"""
    root = Path(project_root)
    try:
        changes, current, sections = compare(root, files)
    except ChangeFailure as exc:
        raise BuildFailure(STAGE_CHANGES, [
            IndexProblem(None, p.path, None, p.reason + (f"（{p.state_kind}）" if p.state_kind else ""))
            for p in exc.problems
        ]) from exc
    try:
        read_scope = scope_registry.resolve(root, files)
        checked, scanner = _check_references(root, read_scope.files, current)
    except (scope_registry.ScopeRegistryError, OSError) as exc:
        raise BuildFailure(STAGE_REFERENCES, [IndexProblem(None, None, "references", str(exc))]) from exc

    owners = {item.path: item.doc_link_id for item in changes.confirmed_documents}
    written = False
    summary: Counter[str] = Counter()
    findings = []
    for change in changes.documents:
        doc_id = change.doc_link_id
        results = checked[doc_id]
        summary.update(result.status for result in results)
        findings.extend(result.to_dict() for result in results if result.status != STATUS_MATCH)
        record = {
            "doc_link_id": doc_id,
            "path": change.new_path,
            "indexed_hash": change.new_hash,
            "sections": [
                {"section_id": section_id, "heading": value.heading,
                 "position": value.position, "content_hash": value.content_hash}
                for section_id, value in sections[doc_id].items()
            ],
            "references": [
                _reference_entry(position, result, owners, scanner)
                for position, result in enumerate(results)
            ],
            "last_check": {
                "result": "failure" if any(result.status == STATUS_UNRESOLVED for result in results) else "success"
            },
        }
        try:
            written |= state_store.save_dlid_record(root, skill, record)
        except state_store.StateStoreError as exc:
            raise BuildFailure(
                STAGE_PUBLISH,
                [IndexProblem(doc_id, change.new_path, "record", f"[DLID 索引]の記録を書けない（{exc.kind}）: {exc}")],
            ) from exc
    findings.sort(key=lambda item: (item["source_path"], item["reference"]["line"], item["reference"]["dlid"]))
    scope = scope_registry.record(root, skill, spec)
    return BuildResult(
        changes, dict(sorted(summary.items())), findings, written,
        tuple([*read_scope.warnings, *scope.warnings]), scope.changed,
    )
