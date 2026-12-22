"""指定した文書から機械的な DLID 索引を構築する。"""

import argparse
import os
import sys
from pathlib import Path

from .. import detail_file, dlid_change, dlid_index, scope_registry, script_output, target_spec

SKILL = "index-dlid"
EXIT_BUILD_FAILED = 3


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=os.getcwd())
    target_spec.add_target_arguments(parser)
    return parser


def _failed(stage: str, problems) -> int:
    script_output.emit_result({
        "errors": [
            f"{stage}: {problem.doc_link_id or problem.path or '-'}: {problem.cause}"
            for problem in problems
        ],
        "stage": stage,
        "problems": [problem.to_dict() for problem in problems],
    })
    return EXIT_BUILD_FAILED


def execute(args: argparse.Namespace) -> int:
    root = Path(os.path.abspath(args.project_root))
    try:
        spec = scope_registry.parse_writer_namespace(args, root)
        key = target_spec.label_of(spec)
        expansion = target_spec.expand(spec, root)
    except target_spec.TargetSpecError as exc:
        return script_output.emit_error(exc.errors)
    except OSError as exc:
        return script_output.emit_error([f"対象指定を展開できない: {exc}"])
    unreadable = [
        dlid_index.IndexProblem(None, problem.path, None, "ディレクトリを読めない")
        for problem in expansion.problems if problem.reason == target_spec.PROBLEM_UNREADABLE
    ]
    if unreadable:
        return _failed("target_scope", unreadable)
    try:
        result = dlid_index.build(root, SKILL, spec, expansion.files)
    except dlid_index.BuildFailure as exc:
        return _failed(exc.stage, exc.problems)
    summary = {
        "key": key,
        "published": result.written,
        "change_summary": result.changes.summary(),
        "reference_check": {"summary": result.reference_summary},
        "excluded_counts": {
            reason: sum(item.reason == reason for item in result.changes.excluded)
            for reason in (dlid_change.REASON_MISSING, dlid_change.REASON_DUPLICATE)
        },
        "problems": [problem.to_dict() for problem in expansion.problems],
        "warnings": [*expansion.warnings, *result.warnings],
        "scope_changed": result.scope_changed,
    }
    detail = {
        "key": key,
        "change_set": result.changes.to_dict(),
        "reference_findings": result.reference_findings,
    }
    return detail_file.emit_with_detail(root, SKILL, key, summary, detail)


def main(argv: list[str] | None = None) -> int:
    return execute(build_parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
