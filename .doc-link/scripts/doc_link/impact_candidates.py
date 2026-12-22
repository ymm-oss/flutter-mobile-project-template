"""鮮度を確認した対象内で、参照先ハッシュと現物の title の差を列挙する。"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

from . import state_store
from .content_hash import document_content_hash, record_matches, title_value
from .dlid_change import ConfirmedDocument, reference_path
from .markdown_reader import read_document
from .references import extract_from_document


class ImpactFailure(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


@dataclass(frozen=True)
class Referrer:
    source_doc_id: str
    source_path: str
    line: int
    definition: str
    label: str
    link_path: str
    fragment: str | None
    target_dlid: str
    target_kind: str
    target_section_id: str | None
    target_heading: str | None
    recorded_hash: str | None
    current_hash: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class ChangedDocument:
    doc_link_id: str
    path: str
    referrers: tuple[Referrer, ...]

    def to_dict(self) -> dict:
        return {
            "doc_link_id": self.doc_link_id,
            "path": self.path,
            "referrers": [referrer.to_dict() for referrer in self.referrers],
        }


@dataclass(frozen=True)
class ImpactResult:
    key: str
    scanned_documents: tuple[str, ...]
    changed_documents: tuple[ChangedDocument, ...]


@dataclass(frozen=True)
class _Target:
    owner: str
    kind: str
    content_hash: str
    section_id: str | None = None
    heading: str | None = None


def _read_record(root: Path, item: ConfirmedDocument) -> tuple[dict, object]:
    try:
        record = state_store.load_dlid_record(root, item.doc_link_id)
        path = (root / item.path).resolve()
        if record["path"] != item.path or not path.is_relative_to(root):
            raise ImpactFailure([f"[DLID 索引]のパスが対象文書と一致しない: {item.path}"])
        text = path.read_bytes().decode("utf-8")
    except (state_store.StateStoreError, OSError, UnicodeDecodeError, RuntimeError) as exc:
        raise ImpactFailure([f"対象の文書・記録を読めない（{item.doc_link_id}）: {exc}"]) from exc
    document = read_document(text)
    if document.frontmatter.doc_link_id != item.doc_link_id or document_content_hash(text) != record["indexed_hash"]:
        raise ImpactFailure([f"[DLID 索引]と現物が一致しない: {item.path}"])
    return record, document


def _referrers(record: dict, document, targets: dict[str, list[_Target]]):
    references = extract_from_document(document)
    entries = sorted(record["references"], key=lambda entry: entry["position"])
    actual = [(position, ref.dlid, reference_path(ref)) for position, ref in enumerate(references)]
    saved = [
        (entry["position"], entry["target_section_id"] or entry["target_doc_id"], entry["recorded_path"])
        for entry in entries
    ]
    if actual != saved:
        raise ImpactFailure([f"[DLID 索引]の参照と参照元の現物が食い違っている: {record['path']}"])
    end_lines = {definition.start_line: definition.end_line for definition in document.references}
    for reference in references:
        candidates = targets.get(reference.dlid, ())
        if len(candidates) != 1:
            # 不在・重複した ID の解決は参照検査に任せる。
            continue
        (target,) = candidates
        if record_matches(reference.recorded_hash, target.content_hash):
            continue
        definition = "".join(document.lines[reference.line:end_lines[reference.line]]).rstrip("\r\n")
        yield target.owner, Referrer(
            record["doc_link_id"], record["path"], reference.line + 1, definition, reference.label,
            reference.path, reference.fragment, reference.dlid, target.kind, target.section_id,
            target.heading, reference.recorded_hash, title_value(target.content_hash),
        )


def enumerate_impact(
    project_root: str | Path, key: str, members: Sequence[ConfirmedDocument]
) -> ImpactResult:
    """指定された文書だけを参照元・参照先として扱う。"""
    root = Path(project_root).resolve()
    targets: dict[str, list[_Target]] = defaultdict(list)
    loaded = []
    paths = {}
    for item in sorted(members, key=lambda member: member.doc_link_id):
        record, document = _read_record(root, item)
        loaded.append((record, document))
        paths[item.doc_link_id] = item.path
        targets[item.doc_link_id].append(_Target(item.doc_link_id, "document", record["indexed_hash"]))
        for section in record["sections"]:
            targets[section["section_id"]].append(_Target(
                item.doc_link_id, "section", section["content_hash"], section["section_id"], section["heading"],
            ))
    changed: dict[str, list[Referrer]] = defaultdict(list)
    scanned = []
    for record, document in loaded:
        for owner, referrer in _referrers(record, document, targets):
            changed[owner].append(referrer)
        if record["references"]:
            scanned.append(record["path"])
    return ImpactResult(
        key,
        tuple(scanned),
        tuple(ChangedDocument(
            owner, paths[owner], tuple(sorted(changed[owner], key=lambda ref: (ref.source_path, ref.line))),
        ) for owner in sorted(changed)),
    )
