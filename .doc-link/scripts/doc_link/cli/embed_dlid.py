"""対象文書へ[DLID]を付与する（embed-dlid の入口 script）。

利用者の文書へ書き込む唯一の入口である。書き込むのは[DLID]だけで（frontmatter の `doc_link_id` と、見出しの
行の末尾）。成功した `apply` では `--key` の対象指定も記録する。書く対象は `--key` と[Index 対象指定]
（`--paths`・`--dirs`・`--exclude` など）で決め、引数の検証と展開は共通モジュール `target_spec` を使う。
記録済み範囲の文書は、候補の衝突照合とリンクの警告のためにだけ読む。
付与計画は `embed_plan`、書き込みと検証・取消しは `dlid_writer`、遷移のガードは `embed_state_machine` を使う。

## 呼び出し方

2 つのサブコマンドに分ける。利用者に確認するのは、重複する[DLID]の原本の確定だけであり、確認は SKILL が行う。
script は確認せず、AI が JSON を組み立てない。

- `plan <対象指定の引数>`: 付与計画を作る。何も書き込まない。重複する[DLID]があれば、すべての該当箇所と原本の
  候補を返す（状態は `原本確認待ち`）。重複が無い、または原本が決まっていれば、状態は `計画確定` である
- `apply <対象指定の引数> [--origin DLID PATH KIND LINE]...`: 付与計画を作り、書き込み、検証する。
  `--origin` は重複した[DLID]の原本の指定で、重複ごとに 1 回渡す。`DLID` は重複した値、`PATH`・`KIND`・`LINE` は
  原本とする箇所である。`KIND` は `document`（`doc_link_id`）か `section`（見出しの行の末尾）、`LINE` は見出しの
  行番号（1 始まり。`document` は `-`）。`plan` の出力の `origin_args` が、そのまま渡せる 4 つの値を持つ。
  原本の指定を求める重複が残るとき、何も書き込まず、終了コード 3 で返す

`--project-root` はプロジェクトルート（既定は現在のディレクトリ）。対象指定のパスは、ここからの相対パスである。

`apply` の各実行は `開始` から始まる。失敗した実行の再実行（E-07）は、新しい実行として文書を読み直し、
書き込み済みの[DLID]を既存の[DLID]として付与計画を作り直す。

## 標準出力

終了コード 0 のとき結果の JSON、それ以外（2 を除く）のときエラーの JSON（`errors` は自然文の配列）を返す。
終了コード 3・4 のエラーの JSON は、`errors` に加えて、利用者へ返す情報（`duplicates`、`written_counts`、`failed`）を持つ。
位置の行番号はすべて 1 始まりである。

書き込む[DLID]の明細（文書・位置・[DLID]）は返さない。`git` の差分で確かめられるためである（要件 D-040）。返すのは件数だけで、
`plan` は `planned_counts`、`apply` は `written_counts` に、`document_ids`（文書の ID の件数）・`section_ids`（セクション
ID の件数）・`replaced`（置き換えた[DLID]の件数。`document_ids`・`section_ids` の内数）を持つ。重複する[DLID]の原本の
確定に要る `duplicates` と、書き込めなかった文書の `failed` は、明細のまま返す。

## 終了コード

| code | 意味                                                                                                                         |
| ---- | ---------------------------------------------------------------------------------------------------------------------------- |
| 0    | 操作が完了した（`plan` は計画を返した。`apply` は全対象を書き込み、検証した。対象が 0 件でも完了である）                     |
| 1    | 区別のないエラー（対象指定の拒否、文書・管理状態を読めない、原本の指定が不正）                                               |
| 2    | 引数を受理できない（`argparse`）                                                                                             |
| 3    | `apply` で、原本の指定を求める重複が残っているので、何も書き込まなかった                                                     |
| 4    | `apply` で、書き込めなかった文書がある。途中まで書いた文書は、ほかの変更を上書きしない範囲で取り消す                       |
"""

import argparse
from functools import partial
import os
import sys
from pathlib import Path

from .. import backend_config, dlid_writer
from .. import embed_plan
from .. import embed_state_machine as sm
from .. import reference_check, scope_registry, script_output
from .. import target_spec
from ..dlid import KIND_DOCUMENT, KIND_SECTION, DlidLocation, issue_dlid
from ..markdown_reader import is_dlid

EXIT_AWAITING_ORIGIN = 3
EXIT_NOT_WRITTEN = 4
SKILL = "embed-dlid"

_KINDS = (KIND_DOCUMENT, KIND_SECTION)


class InputRejected(Exception):
    """引数・原本の指定を受理できない。`errors` に自然文の理由を持つ。"""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    subcommands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("plan", "付与計画を作る（何も書き込まない）"),
        ("apply", "付与計画を作り、[DLID]を書き込み、検証する"),
    ):
        sub = subcommands.add_parser(name, help=help_text)
        sub.add_argument("--project-root", default=os.getcwd())
        target_spec.add_target_arguments(sub)
        if name == "apply":
            sub.add_argument(
                "--origin",
                nargs=4,
                action="append",
                default=None,
                metavar=("DLID", "PATH", "KIND", "LINE"),
                help="重複した[DLID]の原本の指定（重複ごとに 1 回）",
            )
    return parser


def _parse_origins(root: Path, raw: list[list[str]] | None) -> dict[str, tuple]:
    """`--origin` を、重複した[DLID]の値から（パス、種別、行）への対応にする。"""
    origins: dict[str, tuple] = {}
    errors: list[str] = []
    for dlid_value, path, kind, line in raw or []:
        if not is_dlid(dlid_value):
            errors.append(f"--origin の DLID が[DLID]の形式でない: {dlid_value}")
            continue
        if kind not in _KINDS:
            errors.append(f"--origin の KIND は document か section である: {kind}")
            continue
        number: int | None
        if kind == KIND_DOCUMENT:
            if line != "-":
                errors.append(f"--origin の document の LINE は - である: {line}")
                continue
            number = None
        else:
            try:
                # int() の桁数制限も、入力の誤りとして返す。
                line_number = int(line) if line.isdecimal() else 0
            except ValueError:
                line_number = 0
            if line_number < 1:
                errors.append("--origin の section の LINE は 1 以上の整数である")
                continue
            number = line_number - 1
        if dlid_value in origins:
            errors.append(f"同じ[DLID]の原本が複数指定された: {dlid_value}")
            continue
        try:
            normalized = target_spec.normalize_path(str(root), path)
        except target_spec.TargetSpecError as exc:
            errors.extend(exc.errors)
            continue
        origins[dlid_value] = (normalized, kind, number)
    if errors:
        raise InputRejected(errors)
    return origins


def _resolve_origins(
    plan: embed_plan.EmbedPlan, origins: dict[str, tuple]
) -> dict[str, DlidLocation]:
    """原本の指定を、計画が報告した重複の箇所（`DlidLocation`）へ対応させる。"""
    reports = {report.dlid: report for report in plan.duplicates}
    resolved: dict[str, DlidLocation] = {}
    errors: list[str] = []
    for dlid_value, (path, kind, line) in origins.items():
        report = reports.get(dlid_value)
        if report is None:
            errors.append(f"重複していない[DLID]への原本の指定: {dlid_value}")
            continue
        matches = [
            location
            for location in report.locations
            if (location.path, location.kind, location.line) == (path, kind, line)
        ]
        if not matches:
            errors.append(
                f"重複の箇所のどれにも当たらない原本の指定: {dlid_value} {path} {kind}"
            )
            continue
        resolved[dlid_value] = matches[0]
    if errors:
        raise InputRejected(errors)
    return resolved


def _location_to_dict(dlid_value: str, location: DlidLocation) -> dict:
    line = None if location.line is None else location.line + 1
    return {
        "path": location.path,
        "kind": location.kind,
        "line": line,
        "heading": location.heading_text,
        "origin_args": [
            dlid_value,
            location.path,
            location.kind,
            "-" if line is None else str(line),
        ],
    }


def _duplicate_to_dict(report: embed_plan.DuplicateReport) -> dict:
    return {
        "dlid": report.dlid,
        "locations": [_location_to_dict(report.dlid, loc) for loc in report.locations],
        "recorded_paths": list(report.recorded_paths),
        "candidates": [
            _location_to_dict(report.dlid, loc) for loc in report.candidates
        ],
        "origin": (
            None
            if report.origin is None
            else _location_to_dict(report.dlid, report.origin)
        ),
        "implied_by_reissue": report.implied_by_reissue,
        "needs_origin": report.origin is None and not report.implied_by_reissue,
    }


def _counts(kinds: list[str], replaced: int) -> dict:
    """付与する（書き込んだ）[DLID]の件数。明細（文書・位置・[DLID]）は返さない（要件 D-040）。"""
    return {
        "document_ids": sum(1 for kind in kinds if kind == KIND_DOCUMENT),
        "section_ids": sum(1 for kind in kinds if kind == KIND_SECTION),
        "replaced": replaced,
    }


def _failure_to_dict(failure: dlid_writer.DocumentFailure) -> dict:
    return {
        "path": failure.path,
        "location": failure.location,
        "cause": failure.cause,
        "reverted": failure.reverted,
    }


def _emit(payload: dict, code: int) -> int:
    """結果・エラーの JSON を `script_output` の形式で出し、指定の終了コードを返す。

    `script_output.emit_error` は `errors` だけを出して 1 を返すので、終了コード 3・4 で追加の情報
    （`duplicates`・`written_counts`・`failed`）を返すために、同じ書式の `emit_result` を使い、返り値は使わない。
    """
    script_output.emit_result(payload)
    return code


def _fail_run(run: sm.EmbedRun, errors: list[str], extra: dict | None = None) -> dict:
    payload = {"errors": errors, "state": run.state}
    payload.update(extra or {})
    return payload


def execute(args: argparse.Namespace) -> int:
    root = Path(os.path.abspath(args.project_root))
    run = sm.EmbedRun()

    try:
        spec = scope_registry.parse_writer_namespace(args, root)
        origins = _parse_origins(root, getattr(args, "origin", None))
        config = backend_config.load(root)
    except (
        target_spec.TargetSpecError, scope_registry.ScopeRegistryError,
        InputRejected, backend_config.BackendConfigError,
    ) as exc:
        run.apply(sm.EVENT_FAIL, sm.Facts(stage_failed=True))
        return _emit(_fail_run(run, exc.errors), script_output.EXIT_ERROR)

    expansion = target_spec.expand(spec, root)
    run.apply(sm.EVENT_EXPAND, sm.Facts(scope_expanded=True))
    if blockers := [
        p.path for p in expansion.problems if p.reason == target_spec.PROBLEM_SYMLINK_SKIPPED
    ]:
        run.apply(sm.EVENT_FAIL, sm.Facts(stage_failed=True))
        return _emit(_fail_run(
            run, ["シンボリックリンクは対象にできません: " + ", ".join(blockers)],
            {"problems": [p.to_dict() for p in expansion.problems]},
        ), script_output.EXIT_ERROR)
    if args.command == "apply":
        try:
            dlid_writer.writable_paths(root, expansion.files)
        except (OSError, ValueError, RuntimeError) as exc:
            run.apply(sm.EVENT_FAIL, sm.Facts(stage_failed=True))
            return _emit(_fail_run(run, [str(exc)]), script_output.EXIT_ERROR)

    try:
        read_scope = scope_registry.resolve(root, expansion.files)
        issue = partial(issue_dlid, config.dlid_format)
        plan = embed_plan.build_plan(
            root, expansion.files, issue=issue, reserved_files=read_scope.outside,
        )
        if origins:
            plan = embed_plan.build_plan(
                root, expansion.files, origins=_resolve_origins(plan, origins),
                issue=issue, reserved_files=read_scope.outside,
            )
    except embed_plan.PlanFailure as exc:
        run.apply(sm.EVENT_FAIL, sm.Facts(stage_failed=True))
        return _emit(
            _fail_run(
                run,
                [f"{problem.path}: {problem.reason}" for problem in exc.problems],
            ),
            script_output.EXIT_ERROR,
        )
    except (InputRejected, scope_registry.ScopeRegistryError) as exc:
        run.apply(sm.EVENT_FAIL, sm.Facts(stage_failed=True))
        return _emit(_fail_run(run, exc.errors), script_output.EXIT_ERROR)

    duplicates_found = bool(plan.duplicates)
    run.apply(
        sm.EVENT_RECONCILE,
        sm.Facts(reconciled=True, duplicates_found=duplicates_found),
    )
    if duplicates_found and plan.confirmed:
        run.apply(sm.EVENT_CONFIRM_ORIGIN, sm.Facts(origin_confirmed=True))

    common = {
        "problems": [problem.to_dict() for problem in expansion.problems],
        "warnings": [*expansion.warnings, *read_scope.warnings, *plan.warnings],
        "duplicates": [_duplicate_to_dict(report) for report in plan.duplicates],
    }

    if args.command == "plan":
        return _emit(
            {
                "state": run.state,
                "needs_origin": not plan.confirmed,
                "planned_counts": _counts(
                    [item.kind for item in plan.items],
                    sum(1 for item in plan.items if item.replaces is not None),
                ),
                **common,
            },
            script_output.EXIT_OK,
        )

    if not plan.confirmed:
        run.apply(sm.EVENT_FAIL, sm.Facts(origin_abandoned=True))
        return _emit(
            _fail_run(
                run,
                [
                    "原本の指定を求める重複が残っているので、何も書き込まなかった: "
                    + ", ".join(report.dlid for report in plan.unresolved)
                ],
                common,
            ),
            EXIT_AWAITING_ORIGIN,
        )

    before = {}
    for path in sorted({item.path for item in plan.items}):
        try:
            before[path] = (root / path).read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            # 書き込み側が文書を読み直し、失敗が続く場合は書き込まない。
            continue
    result = dlid_writer.apply_scoped_plan(root, plan, targets=expansion.files)
    written_counts = _counts(
        [item.kind for item in result.written],
        sum(1 for item in result.written if item.replaced is not None),
    )
    if result.succeeded:
        run.apply(sm.EVENT_WRITE, sm.Facts(written_and_verified=True))
        scope = scope_registry.record(root, SKILL, spec)
        common["warnings"].extend(
            reference_check.broken_anchor_warnings(root, before, read_scope.files)
        )
        common["warnings"].extend(scope.warnings)
        if scope.changed is not None:
            common["scope_changed"] = scope.changed
        return _emit(
            {"state": run.state, "written_counts": written_counts, **common},
            script_output.EXIT_OK,
        )

    run.apply(sm.EVENT_FAIL, sm.Facts(documents_unwritten=True))
    return _emit(
        _fail_run(
            run,
            [
                f"{failure.path}: {failure.location}: {failure.cause}"
                for failure in result.failed
            ],
            {
                "written_counts": written_counts,
                "failed": [_failure_to_dict(failure) for failure in result.failed],
                **common,
            },
        ),
        EXIT_NOT_WRITTEN,
    )


def main(argv: list[str] | None = None) -> int:
    return execute(build_parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
