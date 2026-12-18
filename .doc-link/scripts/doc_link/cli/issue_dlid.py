"""文書・索引を書き換えずに DLID を発行する。"""

import argparse
from functools import partial
from pathlib import Path

from .. import backend_config, script_output, target_spec
from ..dlid import IssuanceExhausted, UniqueIssuer, issue_dlid


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        number = 0
    if number < 1:
        raise argparse.ArgumentTypeError(f"1 以上の整数ではない: {value!r}")
    return number


def execute(root: Path, count: int) -> int:
    try:
        config = backend_config.load(root)
        scan = target_spec.expand(target_spec.TargetSpec(target_spec.MODE_ALL), root)
        issuer = UniqueIssuer(
            root, partial(issue_dlid, config.dlid_format), reserved_files=scan.files,
        )
        dlids = [issuer() for _ in range(count)]
    except backend_config.BackendConfigError as exc:
        return script_output.emit_error(exc.errors)
    except IssuanceExhausted as exc:
        return script_output.emit_error([str(exc)])
    return script_output.emit_result({
        "dlids": dlids,
        "dlid_format": config.dlid_format,
        "warnings": [
            *issuer.warnings,
            *(f"{p.path}: ディレクトリを読めないので照合から外した"
              for p in scan.problems if p.reason == target_spec.PROBLEM_UNREADABLE),
        ],
    })
