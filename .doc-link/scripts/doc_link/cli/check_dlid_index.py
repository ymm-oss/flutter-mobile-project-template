"""対象の Markdown と機械的な DLID 索引を照合する。"""

import argparse
import os
import sys
from pathlib import Path

from .. import detail_file, dlid_index_check, scope_registry, script_output, target_spec

SKILL = "check-dlid-index"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", default=os.getcwd())
    target_spec.add_target_arguments(parser)
    return parser


def _emit_check(root: Path, check: dlid_index_check.DlidIndexCheck) -> int:
    if check.status == dlid_index_check.STATUS_UNDETERMINABLE:
        return script_output.emit_error(
            ["[DLID 索引]の鮮度を判定できない"] + [cause.describe() for cause in check.causes]
        )
    return detail_file.emit_with_detail(root, SKILL, check.key, check.to_summary(), check.to_detail())


def execute(args: argparse.Namespace) -> int:
    root = Path(os.path.abspath(args.project_root))
    try:
        spec = scope_registry.parse_namespace(args, root, allow_all_scopes=True)
    except target_spec.TargetSpecError as exc:
        return script_output.emit_error(exc.errors)
    return _emit_check(root, dlid_index_check.check_dlid_index(root, spec))


def execute_scoped(root: Path, specs: list[target_spec.TargetSpec], key: str = "all") -> int:
    return _emit_check(root, dlid_index_check.check_scoped(root, specs, key))


def main(argv: list[str] | None = None) -> int:
    return execute(build_parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
