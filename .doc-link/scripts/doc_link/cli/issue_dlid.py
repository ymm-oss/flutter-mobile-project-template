"""文書・索引を書き換えずに DLID を発行する。"""

import argparse
from functools import partial
from pathlib import Path

from .. import backend_config, scope_registry, script_output, target_spec
from ..dlid import IssuanceExhausted, UniqueIssuer, issue_dlid


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        number = 0
    if number < 1:
        raise argparse.ArgumentTypeError(f"1 以上の整数ではない: {value!r}")
    return number


def execute(root: Path, count: int, scopes: list[target_spec.Expansion]) -> int:
    try:
        config = backend_config.load(root)
        read_scope = scope_registry.resolve(
            root, (path for scan in scopes for path in scan.files), require_scope=not scopes,
        )
        issuer = UniqueIssuer(
            root, partial(issue_dlid, config.dlid_format),
            reserved_files=read_scope.files,
        )
        dlids = [issuer() for _ in range(count)]
    except (backend_config.BackendConfigError, scope_registry.ScopeRegistryError) as exc:
        return script_output.emit_error(exc.errors)
    except IssuanceExhausted as exc:
        return script_output.emit_error([str(exc)])
    return script_output.emit_result({
        "dlids": dlids,
        "dlid_format": config.dlid_format,
        "warnings": [
            *read_scope.warnings,
            *issuer.warnings,
            *(warning for scan in scopes for warning in scan.warnings),
            *(f"{p.path}: {p.reason}" for scan in scopes for p in scan.problems),
        ],
    })
