"""鮮度を確認した DLID 索引を使い、直接の変更影響候補を返す。"""

import argparse
import os
import sys
from pathlib import Path

from .. import detail_file, dlid_index_check, impact_candidates, scope_registry, script_output, target_spec
from ..clock import utc_now

SKILL = "check-impact"
GUIDANCE_IMPACT = (
    "`detail_path` の `changed_documents` で参照元ごとに修正の要否を確認する。"
    "確認した参照だけ title に `current_hash` を記録し、もう一度この検査を実行する。"
)
NOTE_SCOPE = "参照元・参照先は指定された範囲の文書に限られる。範囲外の参照の有無は判定しない。"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=os.getcwd())
    target_spec.add_target_arguments(parser)
    return parser


def _emit_check(root: Path, check: dlid_index_check.DlidIndexCheck) -> int:
    if check.status == dlid_index_check.STATUS_UNDETERMINABLE:
        return script_output.emit_error(
            ["[DLID 索引]の鮮度を判定できないので、変更影響候補を返さない"]
            + [cause.describe() for cause in check.causes]
        )
    if check.status != dlid_index_check.STATUS_UP_TO_DATE:
        return detail_file.emit_with_detail(root, SKILL, check.key, check.to_summary(), check.to_detail())
    try:
        result = impact_candidates.enumerate_impact(root, check.key, check.confirmed)
    except impact_candidates.ImpactFailure as exc:
        return script_output.emit_error(["変更影響候補を列挙できない"] + exc.errors)
    changed = [item.to_dict() for item in result.changed_documents]
    summary = {
        "status": check.status,
        "key": check.key,
        "counts": {
            "changed_documents": len(changed),
            "referrers": sum(len(item["referrers"]) for item in changed),
            "excluded": len(check.excluded),
        },
        "scope": {
            "target": check.target_spec,
            "key": result.key,
            "scanned_document_count": len(result.scanned_documents),
            "checked_at": utc_now(),
            "note": NOTE_SCOPE,
        },
        "problems": list(check.problems),
        "warnings": list(check.warnings),
        "guidance": [GUIDANCE_IMPACT] if changed else [],
    }
    detail = {
        "status": check.status,
        "key": check.key,
        "changed_documents": changed,
        "scanned_documents": list(result.scanned_documents),
        "excluded": [item.to_dict() for item in check.excluded],
    }
    return detail_file.emit_with_detail(root, SKILL, check.key, summary, detail)


def execute(args: argparse.Namespace) -> int:
    root = Path(os.path.abspath(args.project_root))
    try:
        spec = scope_registry.parse_namespace(args, root, allow_all_scopes=True)
    except target_spec.TargetSpecError as exc:
        return script_output.emit_error(exc.errors)
    return _emit_check(root, dlid_index_check.check_dlid_index(root, spec))


def execute_scoped(root: Path, specs: list[target_spec.TargetSpec], key: str = "all") -> int:
    """キーごとの展開を保ったまま、和集合で変更影響を検査する。"""
    return _emit_check(root, dlid_index_check.check_scoped(root, specs, key))


def main(argv: list[str] | None = None) -> int:
    return execute(build_parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
