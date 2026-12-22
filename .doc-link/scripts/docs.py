#!/usr/bin/env python3
"""文書 ID の付与・索引・参照検査の共通入口。"""

import argparse
import contextlib
import json
import os
from pathlib import Path
import subprocess
import sys

import resolve_doc_structure as layout
from doc_link import backend_config, scope_registry, state_store, target_spec
from doc_link.cli import issue_dlid, resolve_dlid
from doc_link.file_lock import file_lock
from doc_link.markdown_reader import DLID_FORMATS


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = Path(__file__).resolve().parent
SCOPES = ("specs", "rules", "adr")
CHECKS = {"check-dlid", "check-links", "check-dlid-index", "check-impact", "find-referrers"}
WRITERS = {"embed-dlid", "index-dlid"}
OPERATIONS = CHECKS | WRITERS | {"issue-dlid", "resolve-dlid"}


def emit(payload):
    print(json.dumps(payload, ensure_ascii=False))


def configured_target(root, scope):
    try:
        config, raw = layout.load_doc_structure(str(root))
    except FileNotFoundError as exc:
        raise ValueError(f"{exc}。doc-make-structure で構成を宣言してください") from exc
    result = layout.validate_doc_structure(config, raw)
    if not result.get("valid"):
        raise ValueError(f".doc_structure.yaml: {result}")
    category = "specs" if scope == "adr" else scope
    settings = config.get(category, {})
    dirs = settings.get("root_dirs", [])
    if scope == "adr":
        dirs = [
            path for path, kind in settings.get("doc_types_map", {}).items()
            if kind == "adr" and path in dirs
        ]
    if not dirs:
        raise ValueError(f"{scope} の対象ディレクトリが未定義です")
    return target_spec.parse_target_arguments(
        root=root, key=scope, dirs=dirs, exclude=settings.get("patterns", {}).get("exclude", [])
    )


def select_targets(root, args, parser):
    scopes = tuple(dict.fromkeys(args.scope or ()))
    if scopes:
        if args.key is not None or target_spec.has_target_arguments(args):
            parser.error("--scope と --key・対象指定は併用できません")
        return [configured_target(root, scope) for scope in scopes]

    if scope_registry.is_keyless(args):
        if args.operation in CHECKS:
            scope_registry.all_recorded_spec(root)  # 未構成を空の検査結果にしない
            return [None]
        raise ValueError("--scope、登録済みの --key、または --key と対象を指定してください")

    if args.paths_file is not None:
        args.paths_file = str((Path.cwd() / args.paths_file).resolve())
    spec = (
        scope_registry.recorded_spec(root, args.key)
        if scope_registry.is_key_only(args) else target_spec.parse_namespace(args, root)
    )
    state_store.encode_name(spec.key)
    if args.operation in WRITERS and spec.key in SCOPES and spec.to_dict() != configured_target(root, spec.key).to_dict():
        raise ValueError(f"{spec.key} は .doc_structure.yaml の範囲用のキーです。別のキーを指定してください")
    return [spec]


def target_arguments(spec):
    if spec is None:
        return []
    return [
        "--key", spec.key,
        "--paths-json", json.dumps(spec.paths, ensure_ascii=False),
        "--dirs-json", json.dumps(spec.dirs, ensure_ascii=False),
        "--exclude-json", json.dumps(spec.exclude, ensure_ascii=False),
    ]


def call(root, command, *args):
    module = f"doc_link.cli.{command.replace('-', '_')}"
    completed = subprocess.run(
        [sys.executable, "-B", "-m", module, *args, "--project-root", str(root)],
        cwd=SCRIPTS, capture_output=True, text=True, check=False,
    )
    try:
        response = json.loads(completed.stdout)
    except ValueError:
        response = {"errors": [
            completed.stderr.strip() or completed.stdout.strip()
            or f"{command}: JSON の応答がありません（終了コード {completed.returncode}）"
        ]}
    status = completed.returncode if completed.returncode >= 0 else 1
    if not isinstance(response, dict):
        return 1, {"errors": [f"{command}: JSON オブジェクトの応答がありません"]}
    return status, response


@contextlib.contextmanager
def writer(root):
    try:
        with file_lock(root / ".doc-link/local/writer.lock", blocking=False):
            yield
    except BlockingIOError as exc:
        raise ValueError("この作業ツリーで文書更新が実行中です") from exc


def run_target(root, args, spec):
    target = target_arguments(spec)
    if args.operation == "embed-dlid":
        origins = [part for origin in args.origin or [] for part in ("--origin", *origin)]
        return call(root, "embed-dlid", "apply", *target, *origins)
    if args.operation == "find-referrers":
        target += [f"--dlids={dlid}" for dlid in args.dlids]
    return call(root, args.operation, *target)


def parse():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--project-root", type=Path, default=ROOT)
    operations = parser.add_subparsers(dest="operation", required=True)
    for operation in sorted(OPERATIONS):
        command = operations.add_parser(operation, allow_abbrev=False)
        command.add_argument("--scope", action="append", choices=SCOPES)
        target_spec.add_target_arguments(command)
        if operation == "issue-dlid":
            command.add_argument("--count", type=issue_dlid.positive_int, default=1)
        if operation == "resolve-dlid":
            command.add_argument("dlids", nargs="+")
        if operation == "find-referrers":
            command.add_argument("--dlids", nargs="+", action="extend", required=True)
        if operation == "embed-dlid":
            command.add_argument("--origin", nargs=4, action="append",
                                 metavar=("DLID", "PATH", "KIND", "LINE"))
    config = operations.add_parser("config", allow_abbrev=False)
    config.add_argument("--dlid-format", choices=DLID_FORMATS)
    config.add_argument("--symlinks", choices=("skip", "follow"))
    operations.add_parser("resolve-dir").add_argument("arguments", nargs=argparse.REMAINDER)
    return parser, parser.parse_args()


def main():
    os.environ["PYTHONUTF8"] = "1"
    parser, args = parse()
    root = args.project_root.resolve()
    try:
        if not root.is_dir():
            raise ValueError(f"プロジェクトルートがディレクトリではありません: {root}")
        if args.operation == "resolve-dir":
            bits = args.arguments
            if bits[:1] == ["--"]:
                bits = bits[1:]
            if any(bit.split("=", 1)[0] in ("--project-root", "--doc-structure") for bit in bits):
                parser.error("プロジェクトの設定以外への参照は指定できません")
            return subprocess.call(
                [sys.executable, "-B", str(SCRIPTS / "resolve_doc_structure.py"),
                 "--project-root", str(root), *bits], cwd=root,
            )
        if args.operation == "config":
            options = []
            if args.dlid_format is not None:
                options += ["--dlid-format", args.dlid_format]
            if args.symlinks is not None:
                options += ["--symlinks", args.symlinks]
            with writer(root) if options else contextlib.nullcontext():
                code, payload = call(root, "config-backend", *options)
            emit(payload)
            return code

        specs = select_targets(root, args, parser)
        if args.operation == "issue-dlid":
            return issue_dlid.execute(root, args.count, [target_spec.expand(spec, root) for spec in specs])
        if args.operation == "resolve-dlid":
            return resolve_dlid.execute_scoped(root, args.dlids, specs)
        result = {}
        code = 0
        with writer(root) if args.operation in WRITERS else contextlib.nullcontext():
            for spec in specs:
                status, response = run_target(root, args, spec)
                result[spec.key if spec is not None else "all"] = {**response, "exit_code": status}
                code = max(code, status)
        emit({"status": "error" if code else "ok", "scopes": result})
        return code
    except (OSError, ValueError, target_spec.TargetSpecError, scope_registry.ScopeRegistryError,
            backend_config.BackendConfigError, state_store.StateStoreError) as exc:
        emit({"status": "error", "errors": getattr(exc, "errors", [str(exc)])})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
