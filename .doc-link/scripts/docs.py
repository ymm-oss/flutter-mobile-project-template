#!/usr/bin/env python3
"""プロジェクト内の文書ツールの共通入口。"""

import argparse
import contextlib
from glob import escape
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys

import resolve_doc_structure as layout
from doc_link import backend_config, target_spec
from doc_link.cli import issue_dlid
from doc_link.file_lock import file_lock
from doc_link.markdown_reader import DLID_FORMATS


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = Path(__file__).resolve().parent
SCOPES = ("specs", "rules", "adr")
DEFAULT_SCOPES = ("specs", "rules")
READ_CHECKS = {"check-dlid", "check-links", "check-toc", "check-impact", "find-referrers"}
ADMIN = {
    "generic", "list", "trash", "trashed", "restore", "delete-series",
}


def emit(value):
    print(json.dumps(value, ensure_ascii=False))


def scopes(values):
    return tuple(dict.fromkeys(values or DEFAULT_SCOPES))


def targets(root, scope):
    config, raw = layout.load_doc_structure(str(root))
    result = layout.validate_doc_structure(config, raw)
    if not result.get("valid"):
        raise ValueError(f".doc_structure.yaml: {result}")
    category = "specs" if scope == "adr" else scope
    settings = config.get(category, {})
    dirs = settings.get("root_dirs", [])
    if scope == "adr":
        dirs = [key for key, value in settings.get("doc_types_map", {}).items()
                if value == "adr" and key in dirs]
        if len(dirs) != 1:
            raise ValueError("specs に ADR ディレクトリを一つ宣言してください")
    if not dirs:
        raise ValueError(f"{category} の root_dirs が未定義です")
    return [
        "--key", scope,
        "--dirs-json", json.dumps(dirs, ensure_ascii=False),
        "--exclude-json", json.dumps(settings.get("patterns", {}).get("exclude", []),
                                     ensure_ascii=False),
    ]


def call(root, command, *args):
    module = f"doc_link.cli.{command.replace('-', '_')}"
    completed = subprocess.run(
        [sys.executable, "-m", module, *args], cwd=SCRIPTS,
        capture_output=True, text=True, check=False,
    )
    try:
        response = json.loads(completed.stdout)
    except ValueError:
        response = {"errors": [completed.stderr.strip() or completed.stdout.strip()
                               or f"{command}: JSON の応答がありません"]}
    return completed.returncode, response


def spec_for(root, target):
    parser = argparse.ArgumentParser(add_help=False)
    target_spec.add_target_arguments(parser)
    return target_spec.parse_namespace(parser.parse_args(target), root)


def explicit_target(root, args, parser):
    files = ("paths_file", "target_file")
    values = ("key", "paths_json", "dirs_json", "exclude_json", *files)
    target = ["--all"] if args.all_targets else []
    for name in values:
        value = getattr(args, name)
        if value is not None:
            if name in files:
                value = str((root / value).resolve())
            target.append(f"--{name.replace('_', '-')}={value}")
    for name in ("paths", "dirs", "exclude"):
        if items := getattr(args, name):
            target += [f"--{name}={item}" for item in items]
    if not target:
        return None
    if args.scope:
        parser.error("--scope と明示的な対象指定は併用できません")
    try:
        spec = spec_for(root, target)
        if (args.operation in ("build", "query", "check-toc", "check-impact")
                and spec.key in SCOPES and spec != spec_for(root, targets(root, spec.key))):
            raise ValueError(f"{spec.key} は --scope 用のキーです。別の --key を指定してください")
    except target_spec.TargetSpecError as exc:
        raise ValueError("; ".join(exc.errors)) from exc
    return ("target-file" if args.target_file else target_spec.toc_key_of(spec), target)


def prepare_build(root, spec):
    expansion = target_spec.expand(spec, root)
    if any(problem.reason != "no_match" for problem in expansion.problems):
        return 1, {"stage": "target_scope", **expansion.to_dict()}
    if expansion.files and any((root / name).is_file()
                               for name in ("dprint.jsonc", "dprint.json", ".dprint.jsonc", ".dprint.json")):
        # dprint はパスでなく glob として解釈するため、対象外に展開させない。
        patterns = [f"./{escape(path)}" for path in expansion.files]
        for offset in range(0, len(patterns), 100):
            completed = subprocess.run(
                ["mise", "exec", "--", "dprint", "fmt", "--allow-no-files",
                 "--", *patterns[offset:offset + 100]], cwd=root,
                capture_output=True, text=True, check=False,
            )
            if completed.returncode:
                return completed.returncode, {"stage": "format", "errors": [
                    completed.stderr.strip() or completed.stdout.strip()]}
    return 0, {}


@contextlib.contextmanager
def writer(root):
    """CLI の書き込みを worktree 単位で排他する。"""
    try:
        with file_lock(root / ".doc-link/local/writer.lock", blocking=False):
            yield
    except BlockingIOError as exc:
        raise ValueError("この worktree で文書更新が実行中です") from exc


def reservation(root):
    return root / ".doc-link" / "local" / "active-build"


def require_build_owner(root, build_id=None):
    active = reservation(root)
    if active.is_file():
        owner = active.read_text(encoding="utf-8").strip()
        if owner != build_id:
            raise ValueError(f"{owner} は生成待ちです。同じ ID で再開するか、"
                             "中止する場合は abandon-build を実行してください")
    elif build_id is not None:
        raise ValueError("再開できる構築がありません")


def run_scope(root, args, target):
    location = ["--project-root", str(root)]
    if args.operation == "query":
        options = [f"--task={args.task}"]
        if args.choice:
            options += ["--choice", args.choice]
        if args.docdb_startup:
            options += ["--docdb-startup", args.docdb_startup]
        return call(root, "query-docs", "prepare", *location, *target, *options)
    if args.operation == "build":
        embedded = None
        with writer(root):
            require_build_owner(root, args.build_id)
            if args.prepare_documents:
                try:
                    backend_config.load(root)
                except backend_config.BackendConfigError as exc:
                    return 1, {"stage": "config", "errors": exc.errors}
                code, preparation = prepare_build(root, spec_for(root, target))
                if code:
                    return code, preparation
                code, embedded = embed(root, args, location, target)
                if code:
                    return code, {"stage": "embed-dlid", **embedded}
            options = ["--build-id", args.build_id] if args.build_id else []
            if args.docdb_startup:
                options += ["--docdb-startup", args.docdb_startup]
            code, result = call(root, "index-docs", "advance", *location,
                                *target, *options)
            if result.get("action") == "invoke_toc_updater":
                active = reservation(root)
                temporary = active.with_suffix(".tmp")
                temporary.write_text(result["build_id"] + "\n", encoding="utf-8")
                temporary.replace(active)
            elif args.build_id and (code >= 3 or code == 0):
                reservation(root).unlink(missing_ok=True)
        return code, {**result, **({"dlid": embedded} if embedded is not None else {})}
    if args.operation == "embed-dlid":
        with writer(root):
            require_build_owner(root)
            return embed(root, args, location, target)
    if args.operation == "find-referrers":
        return call(root, args.operation, *location, *target,
                    *(f"--dlids={dlid}" for dlid in args.dlids))
    return call(root, args.operation, *location, *target)


def embed(root, args, location, target):
    options = [
        item
        for origin in args.origin or []
        for item in ("--origin", *origin)
    ]
    return call(root, "embed-dlid", "apply", *location, *target, *options)


def parse():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=ROOT)
    operations = parser.add_subparsers(dest="operation", required=True)
    for operation in ("query", "build", "embed-dlid", *sorted(READ_CHECKS)):
        command = operations.add_parser(operation, allow_abbrev=False)
        command.add_argument("--scope", action="append", choices=SCOPES)
        target_spec.add_target_arguments(command)
        if operation in ("query", "build"):
            command.add_argument("--docdb-startup", choices=("start", "toc"))
        if operation == "query":
            command.add_argument("--task", required=True)
            command.add_argument("--choice", choices=("existing", "rebuild"))
        if operation == "find-referrers":
            command.add_argument("--dlids", nargs="+", action="extend", required=True)
        if operation in ("build", "embed-dlid"):
            command.add_argument("--origin", nargs=4, action="append",
                                 metavar=("DLID", "PATH", "KIND", "LINE"))
        if operation == "build":
            command.add_argument("--build-id")
            command.add_argument("--prepare-documents", action="store_true",
                                 help="索引構築の前に対象 Markdown を整形し DLID を付与する")
    for name in ("collect", "cleanup"):
        operations.add_parser(name).add_argument("--search-id", required=True)
    operations.add_parser("abandon-build").add_argument("--build-id", required=True)
    operations.add_parser("resolve-dlid").add_argument("dlids", nargs="+")
    operations.add_parser("issue-dlid").add_argument(
        "--count", type=issue_dlid.positive_int, default=1,
    )
    backend = operations.add_parser("backend")
    backend.add_argument("--backend", choices=backend_config.BACKENDS)
    backend.add_argument("--dlid-format", choices=DLID_FORMATS)
    operations.add_parser("resolve-dir").add_argument("arguments", nargs=argparse.REMAINDER)
    operations.add_parser("db").add_argument("arguments", nargs=argparse.REMAINDER)
    for operation in ("worker-build", "worker-query"):
        operations.add_parser(operation).add_argument("arguments", nargs=argparse.REMAINDER)
    return parser, parser.parse_args()


def main():
    # Windows でも、子 CLI の JSON を親と同じ UTF-8 で読み書きする。
    os.environ["PYTHONUTF8"] = "1"
    parser, args = parse()
    root = args.project_root.resolve()
    location = ["--project-root", str(root)]
    try:
        if args.operation == "issue-dlid":
            return issue_dlid.execute(root, args.count)
        if args.operation in ("worker-build", "worker-query"):
            bits = args.arguments
            if bits[:1] == ["--"]:
                bits = bits[1:]
            if args.operation == "worker-build":
                from doc_link.cli import index_docs
                if (not bits or bits[0] not in ("request", "deliver")
                        or any(bit.split("=", 1)[0] == "--project-root" for bit in bits)):
                    parser.error("構築 Agent の操作は request または deliver です")
                return index_docs.main([bits[0], *bits[1:], *location])
            from doc_link.cli import worker_io
            os.chdir(root)
            if len(bits) == 3 and bits[0] == "answer" and bits[2].startswith("--json="):
                return worker_io.main(bits[:2], stdin=StringIO(bits[2].split("=", 1)[1]))
            return worker_io.main(bits)
        if args.operation in ("resolve-dir", "db"):
            bits = args.arguments
            if bits[:1] == ["--"]:
                bits = bits[1:]
            if args.operation == "resolve-dir":
                path = SCRIPTS / "resolve_doc_structure.py"
                if any(bit.split("=", 1)[0] in ("--project-root", "--doc-structure")
                       for bit in bits):
                    parser.error("プロジェクトの設定以外への参照は指定できません")
            else:
                if not bits or bits[0] not in ADMIN:
                    parser.error("doc-db の操作を指定してください")
                path = SCRIPTS / "admin" / "doc_db_ops.py"
                if bits[0] != "generic":
                    bits = ["db", *bits]
            return subprocess.call([sys.executable, str(path), *location, *bits], cwd=root)
        if args.operation in ("collect", "cleanup"):
            code, result = call(root, "query-docs", args.operation, *location,
                                "--search-id", args.search_id)
        elif args.operation == "abandon-build":
            with writer(root):
                require_build_owner(root, args.build_id)
                reservation(root).unlink()
            code, result = 0, {"status": "ok", "build_id": args.build_id}
        elif args.operation == "resolve-dlid":
            code, result = call(root, "resolve-dlid", *location, "--", *args.dlids)
        elif args.operation == "backend":
            options = []
            if args.backend is not None:
                options += ["--backend", args.backend]
            if args.dlid_format is not None:
                options += ["--dlid-format", args.dlid_format]
            with writer(root) if options else contextlib.nullcontext():
                if options:
                    require_build_owner(root)
                code, result = call(root, "config-backend", *location, *options)
        else:
            selected = scopes(args.scope)
            explicit = explicit_target(root, args, parser)
            if args.operation == "build":
                if args.build_id and (args.prepare_documents or args.origin):
                    parser.error("構築再開時には文書を準備できません")
                if args.origin and not args.prepare_documents:
                    parser.error("--origin には --prepare-documents が必要です")
                if args.build_id and not explicit and len(selected) != 1:
                    parser.error("構築再開には元の対象指定が必要です")
            selection = (
                [explicit] if explicit
                else [(scope, targets(root, scope)) for scope in selected]
            )
            result = {"scopes": {}}
            code = 0
            for index, (scope, target) in enumerate(selection):
                try:
                    status, response = run_scope(root, args, target)
                except (OSError, ValueError) as exc:
                    status, response = 1, {"errors": [str(exc)]}
                code = max(code, status)
                result["scopes"][scope] = {"exit_code": status, **response}
                if args.operation == "build" and response.get("action") == "invoke_toc_updater":
                    result["pending_scopes"] = [remaining for remaining, _ in selection[index + 1:]]
                    break
            done = {"query": {"docdb_result"}, "build": {"done"}}.get(args.operation)
            waiting = done is not None and any(
                item.get("action") not in done for item in result["scopes"].values())
            result["status"] = "error" if code else "pending" if waiting else "ok"
        emit(result)
        return code
    except (OSError, ValueError) as exc:
        emit({"status": "error", "errors": [str(exc)]})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
