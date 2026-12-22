"""DLID 発行形式とシンボリックリンクの扱いを読み書きする。

`--dlid-format` と `--symlinks` の両方を省略すると表示だけを行う。
設定値や引数が不正な場合、設定ファイルは書き換えない。
"""

import argparse
import os
import sys
from pathlib import Path

from .. import backend_config
from .. import script_output
from ..markdown_reader import DLID_FORMATS

OPERATION_SHOW = "show"
OPERATION_SET = "set"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--project-root", default=os.getcwd())
    parser.add_argument("--dlid-format", choices=DLID_FORMATS)
    parser.add_argument("--symlinks", choices=backend_config.SYMLINK_POLICIES)
    return parser


def written_notice(saved: backend_config.SaveResult) -> str:
    changes = [
        f"`{key}`: `{before}` → `{after}`"
        for key, before, after in (
            ("dlid_format", saved.previous_dlid_format, saved.dlid_format),
            ("symlinks", saved.previous_symlinks, saved.symlinks),
        )
        if before != after
    ]
    return f"共有設定 `.doc-link/config.json` を変更した（{', '.join(changes)}）"


def execute(args: argparse.Namespace) -> int:
    root = Path(os.path.abspath(args.project_root))
    path = str(backend_config.config_path(root))
    try:
        if args.dlid_format is None and args.symlinks is None:
            config = backend_config.load(root)
            result = {
                "operation": OPERATION_SHOW,
                "dlid_format": config.dlid_format,
                "symlinks": config.symlinks,
                "present": config.present,
                "changed": False,
                "previous_dlid_format": None,
                "previous_symlinks": None,
                "config_path": path,
                "notice": None,
            }
        else:
            saved = backend_config.save(root, args.dlid_format, args.symlinks)
            result = {
                "operation": OPERATION_SET,
                "dlid_format": saved.dlid_format,
                "symlinks": saved.symlinks,
                "present": saved.present_before or saved.changed,
                "changed": saved.changed,
                "previous_dlid_format": (
                    saved.previous_dlid_format
                    if saved.dlid_format != saved.previous_dlid_format else None
                ),
                "previous_symlinks": (
                    saved.previous_symlinks
                    if saved.symlinks != saved.previous_symlinks else None
                ),
                "config_path": path,
                "notice": (
                    written_notice(saved)
                    if saved.changed
                    else None
                ),
            }
    except backend_config.BackendConfigError as exc:
        return script_output.emit_error(exc.errors)
    return script_output.emit_result(result)


def main(argv: list[str] | None = None) -> int:
    return execute(build_parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
