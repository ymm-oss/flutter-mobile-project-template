"""対象指定を展開し、機械索引の鮮度を判定する。"""

from dataclasses import asdict, dataclass
from pathlib import Path

from . import dlid_change, target_spec

STATUS_NOT_BUILT = "not_built"
STATUS_UP_TO_DATE = "up_to_date"
STATUS_UPDATE_NEEDED = "update_needed"
STATUS_UNDETERMINABLE = "undeterminable"


@dataclass(frozen=True)
class Cause:
    target: str | None
    reason: str
    kind: str | None = None

    def describe(self) -> str:
        return f"{self.target}: {self.reason}" if self.target else self.reason


@dataclass(frozen=True)
class DlidIndexCheck:
    status: str
    key: str
    target_spec: dict
    documents: tuple[dlid_change.DocumentChange, ...] = ()
    sections: tuple[dlid_change.SectionChange, ...] = ()
    excluded: tuple[dlid_change.ExcludedDocument, ...] = ()
    confirmed: tuple[dlid_change.ConfirmedDocument, ...] = ()
    counts: dict | None = None
    causes: tuple[Cause, ...] = ()
    problems: tuple[dict, ...] = ()
    warnings: tuple[str, ...] = ()

    def to_summary(self) -> dict:
        return {
            "status": self.status,
            "key": self.key,
            "target_spec": self.target_spec,
            "counts": self.counts,
            "causes": [asdict(cause) for cause in self.causes],
            "problems": list(self.problems),
            "warnings": list(self.warnings),
        }

    def to_detail(self) -> dict:
        return {
            "status": self.status,
            "key": self.key,
            "documents": [item.to_dict() for item in self.documents],
            "sections": [item.to_dict() for item in self.sections],
            "excluded": [item.to_dict() for item in self.excluded],
        }


def check_dlid_index(project_root: str | Path, spec: target_spec.TargetSpec) -> DlidIndexCheck:
    return check_scoped(project_root, [spec], target_spec.label_of(spec))


def check_scoped(
    project_root: str | Path, specs: list[target_spec.TargetSpec], key: str
) -> DlidIndexCheck:
    """個々の除外指定を適用した後、対象文書の和集合を一度に照合する。"""
    root = Path(project_root)
    common = {
        "key": key,
        "target_spec": specs[0].to_dict() if len(specs) == 1 else {"scopes": [s.to_dict() for s in specs]},
    }
    if not specs:
        return DlidIndexCheck(
            STATUS_UNDETERMINABLE,
            causes=(Cause(None, "対象指定がない", "expansion"),),
            **common,
        )
    files = set()
    problems = []
    warnings = []
    causes = []
    for spec in specs:
        try:
            expansion = target_spec.expand(spec, root)
        except OSError as exc:
            causes.append(Cause(exc.filename, f"対象指定を展開できない: {exc}", "expansion"))
            continue
        files.update(expansion.files)
        warnings.extend(expansion.warnings)
        problems.extend(problem.to_dict() for problem in expansion.problems)
        causes.extend(
            Cause(problem.path, "ディレクトリを読めない", "expansion")
            for problem in expansion.problems
            if problem.reason == target_spec.PROBLEM_UNREADABLE
        )
    common.update({
        "problems": tuple(problems),
        "warnings": tuple(dict.fromkeys(warnings)),
    })
    if causes:
        return DlidIndexCheck(STATUS_UNDETERMINABLE, causes=tuple(causes), **common)
    try:
        paths = target_spec.dedupe_by_entity(str(root.absolute()), sorted(files))
        changes = dlid_change.build_dlid_change_set(root, paths)
    except dlid_change.ChangeFailure as exc:
        return DlidIndexCheck(
            STATUS_UNDETERMINABLE,
            causes=tuple(Cause(p.path, p.reason, p.state_kind or exc.kind) for p in exc.problems),
            **common,
        )
    except OSError as exc:
        return DlidIndexCheck(
            STATUS_UNDETERMINABLE, causes=(Cause(exc.filename, str(exc), "expansion"),), **common,
        )
    changed = tuple(item for item in changes.documents if not item.unchanged)
    counts = {
        "new": sum(dlid_change.CHANGE_NEW in item.kinds for item in changed),
        "path_changed": sum(dlid_change.CHANGE_PATH in item.kinds for item in changed),
        "content_changed": sum(dlid_change.CHANGE_CONTENT in item.kinds for item in changed),
        "references_changed": sum(dlid_change.CHANGE_REFERENCES in item.kinds for item in changed),
        "sections": len(changes.sections),
        "missing_id": sum(item.reason == dlid_change.REASON_MISSING for item in changes.excluded),
        "duplicate_id": sum(item.reason == dlid_change.REASON_DUPLICATE for item in changes.excluded),
    }
    if changes.first_build and changes.confirmed_documents:
        status = STATUS_NOT_BUILT
    elif changed or changes.sections:
        status = STATUS_UPDATE_NEEDED
    else:
        status = STATUS_UP_TO_DATE
    return DlidIndexCheck(
        status, documents=changed, sections=changes.sections,
        excluded=changes.excluded, confirmed=changes.confirmed_documents, counts=counts, **common,
    )
