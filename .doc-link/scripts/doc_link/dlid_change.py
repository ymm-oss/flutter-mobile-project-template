"""現物を文書 ID ごとの機械索引と比較する。対象から離脱した文書は比較しない。"""

from collections import Counter
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

from . import state_store
from .content_hash import document_content_hash, section_content_hashes
from .markdown_reader import read_document
from .references import extract_from_document

REASON_MISSING = "missing"
REASON_DUPLICATE = "duplicate"
CHANGE_NEW = "new"
CHANGE_PATH = "path_changed"
CHANGE_CONTENT = "content_changed"
CHANGE_REFERENCES = "references_changed"
SECTION_ADDED = "added"
SECTION_DELETED = "deleted"
SECTION_MOVED = "moved"
SECTION_HEADING = "heading_changed"
SECTION_BODY = "body_changed"
FAILURE_DOCUMENT_UNREADABLE = "document_unreadable"
FAILURE_STATE_UNREADABLE = "state_unreadable"


@dataclass(frozen=True)
class Problem:
    path: str
    reason: str
    state_kind: str | None = None


class ChangeFailure(Exception):
    def __init__(self, kind: str, problems: list[Problem]):
        self.kind = kind
        self.problems = tuple(problems)
        super().__init__("; ".join(f"{p.path}: {p.reason}" for p in problems))


@dataclass(frozen=True)
class ConfirmedDocument:
    doc_link_id: str
    path: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class ExcludedDocument:
    path: str
    reason: str
    doc_link_id: str | None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class ReferenceValue:
    position: int
    target_dlid: str
    recorded_path: str


@dataclass(frozen=True)
class DocumentChange:
    doc_link_id: str
    kinds: tuple[str, ...]
    old_path: str | None
    new_path: str
    old_hash: str | None
    new_hash: str
    old_references: tuple[ReferenceValue, ...] | None
    new_references: tuple[ReferenceValue, ...]

    @property
    def unchanged(self) -> bool:
        return not self.kinds

    def to_dict(self) -> dict:
        value = asdict(self)
        old = value["old_references"]
        return {
            **value,
            "kinds": list(self.kinds),
            "unchanged": self.unchanged,
            "old_references": None if old is None else list(old),
            "new_references": list(value["new_references"]),
        }


@dataclass(frozen=True)
class SectionValue:
    doc_link_id: str
    position: int
    heading: str
    content_hash: str


@dataclass(frozen=True)
class SectionChange:
    section_id: str
    kinds: tuple[str, ...]
    old: SectionValue | None
    new: SectionValue | None

    def to_dict(self) -> dict:
        return {**asdict(self), "kinds": list(self.kinds)}


@dataclass(frozen=True)
class ChangeSet:
    confirmed_documents: tuple[ConfirmedDocument, ...]
    excluded: tuple[ExcludedDocument, ...]
    documents: tuple[DocumentChange, ...]
    sections: tuple[SectionChange, ...]
    first_build: bool

    def to_dict(self) -> dict:
        return {
            "first_build": self.first_build,
            "confirmed_documents": [item.to_dict() for item in self.confirmed_documents],
            "excluded": [item.to_dict() for item in self.excluded],
            "documents": [item.to_dict() for item in self.documents],
            "sections": [item.to_dict() for item in self.sections],
        }

    def summary(self) -> dict:
        documents = Counter(kind for item in self.documents for kind in (item.kinds or ("unchanged",)))
        sections = Counter(kind for item in self.sections for kind in item.kinds)
        return {
            "first_build": self.first_build,
            "confirmed_documents": len(self.confirmed_documents),
            "documents": {kind: documents[kind] for kind in (
                CHANGE_NEW, CHANGE_CONTENT, CHANGE_REFERENCES, CHANGE_PATH, "unchanged",
            )},
            "sections": {kind: sections[kind] for kind in (
                SECTION_ADDED, SECTION_DELETED, SECTION_MOVED, SECTION_HEADING, SECTION_BODY,
            )},
        }


def current_sections(current: dict) -> dict[str, dict[str, SectionValue]]:
    """文書ごとに節の事実を保存する。同じ文書で重複した節 ID は最初の出現を採る。"""
    sections = {}
    for doc_id, (_, document, text) in current.items():
        values: dict[str, SectionValue] = {}
        position = 0
        for heading, content_hash in zip(document.headings, section_content_hashes(text)):
            if heading.section_id is None:
                continue
            values.setdefault(
                heading.section_id,
                SectionValue(doc_id, position, heading.text_without_id, content_hash),
            )
            position += 1
        sections[doc_id] = values
    return sections


def _read_current(root: Path, files: Iterable[str]) -> tuple[dict, list[ExcludedDocument]]:
    parsed = []
    problems = []
    for path in dict.fromkeys(files):
        try:
            text = (root / path).read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            problems.append(Problem(path, f"対象文書を読めない: {exc}"))
            continue
        parsed.append((path, read_document(text), text))
    if problems:
        raise ChangeFailure(FAILURE_DOCUMENT_UNREADABLE, problems)
    duplicates = Counter(document.frontmatter.doc_link_id for _, document, _ in parsed)
    current = {}
    excluded = []
    for path, document, text in parsed:
        doc_id = document.frontmatter.doc_link_id
        if doc_id is None:
            excluded.append(ExcludedDocument(path, REASON_MISSING, None))
        elif duplicates[doc_id] > 1:
            excluded.append(ExcludedDocument(path, REASON_DUPLICATE, doc_id))
        else:
            current[doc_id] = path, document, text
    return current, excluded


def _load_baseline(root: Path, ids: Iterable[str]) -> dict[str, dict]:
    records = {}
    problems = []
    for doc_id in ids:
        try:
            record = state_store.load_dlid_record(root, doc_id)
        except state_store.StateStoreError as exc:
            if exc.kind not in (state_store.KIND_MISSING, state_store.KIND_LEGACY):
                problems.append(Problem(str(exc.path) if exc.path else doc_id, str(exc), exc.kind))
            continue
        if record["indexed_hash"] is not None:
            records[doc_id] = record
    if problems:
        raise ChangeFailure(FAILURE_STATE_UNREADABLE, problems)
    return records


def reference_path(reference) -> str:
    return reference.path + ("#" + reference.fragment if reference.fragment is not None else "")


def _document_change(doc_id: str, path: str, document, text: str, before: dict | None) -> DocumentChange:
    new_hash = document_content_hash(text)
    now = tuple(
        ReferenceValue(position, reference.dlid, reference_path(reference))
        for position, reference in enumerate(extract_from_document(document))
    )
    if before is None:
        return DocumentChange(doc_id, (CHANGE_NEW,), None, path, None, new_hash, None, now)
    old = tuple(
        ReferenceValue(entry["position"], entry["target_section_id"] or entry["target_doc_id"], entry["recorded_path"])
        for entry in sorted(before["references"], key=lambda entry: entry["position"])
    )
    kinds = tuple(kind for kind, changed in (
        (CHANGE_PATH, before["path"] != path),
        (CHANGE_CONTENT, before["indexed_hash"] != new_hash),
        (CHANGE_REFERENCES, old != now),
    ) if changed)
    return DocumentChange(doc_id, kinds, before["path"], path, before["indexed_hash"], new_hash, old, now)


def _section_changes(records: dict, by_document: dict) -> tuple[SectionChange, ...]:
    old_by_id: dict[str, dict[str, SectionValue]] = {}
    new_by_id: dict[str, dict[str, SectionValue]] = {}
    for doc_id, record in records.items():
        for entry in record["sections"]:
            value = SectionValue(doc_id, entry["position"], entry["heading"], entry["content_hash"])
            old_by_id.setdefault(entry["section_id"], {})[doc_id] = value
    for doc_id, sections in by_document.items():
        for section_id, value in sections.items():
            new_by_id.setdefault(section_id, {})[doc_id] = value
    result = []
    for section_id in sorted(old_by_id.keys() | new_by_id.keys()):
        before = old_by_id.get(section_id, {})
        after = new_by_id.get(section_id, {})
        pairs = [(before[doc_id], after[doc_id]) for doc_id in sorted(before.keys() & after.keys())]
        removed = [before[doc_id] for doc_id in sorted(before.keys() - after.keys())]
        added = [after[doc_id] for doc_id in sorted(after.keys() - before.keys())]
        if len(removed) == len(added) == 1:
            pairs.append((removed.pop(), added.pop()))
        result.extend(SectionChange(section_id, (SECTION_DELETED,), value, None) for value in removed)
        result.extend(SectionChange(section_id, (SECTION_ADDED,), None, value) for value in added)
        for old, new in pairs:
            kinds = []
            if (old.doc_link_id, old.position) != (new.doc_link_id, new.position):
                kinds.append(SECTION_MOVED)
            if old.heading != new.heading:
                kinds.append(SECTION_HEADING)
            elif old.content_hash != new.content_hash:
                kinds.append(SECTION_BODY)
            if kinds:
                result.append(SectionChange(section_id, tuple(kinds), old, new))
    return tuple(result)


def compare(project_root: str | Path, files: Iterable[str]) -> tuple[ChangeSet, dict, dict]:
    """差分と、それを計算した文書・節のスナップショットを返す。"""
    root = Path(project_root)
    current, excluded = _read_current(root, files)
    records = _load_baseline(root, current)
    sections = current_sections(current)
    changes = ChangeSet(
        tuple(ConfirmedDocument(doc_id, path) for doc_id, (path, _, _) in current.items()),
        tuple(excluded),
        tuple(_document_change(doc_id, *parsed, records.get(doc_id)) for doc_id, parsed in current.items()),
        _section_changes(records, sections),
        not records,
    )
    return changes, current, sections


def build_dlid_change_set(project_root: str | Path, files: Iterable[str]) -> ChangeSet:
    changes, _, _ = compare(project_root, files)
    return changes
