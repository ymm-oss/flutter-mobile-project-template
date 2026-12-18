"""検索基盤と DLID 発行形式の共有設定を読み書きする。

`--backend` と `--dlid-format` が無いときは、現行設定の表示だけを行う。
設定ファイルの書式は、共通モジュール `backend_config` だけが知る。この script は、書式を知らない。

書くのは設定ファイル（`.doc-link/config.json`）だけである。[Index 対象文書]と管理状態（`.doc-link/documents/`・
`.doc-link/tocs/`）には、何も書き込まない。設定を変えてよいかの確認は、この script を呼ぶ側が行う。この script は、
渡された値を書き込みの指示として扱い、利用者に確認しない。

## 呼び出し方

`config_backend.py [--project-root DIR] [--backend auto|toc] [--dlid-format short|long]`。
`--backend` の値が `auto` と `toc` 以外のときは、`argparse` が拒否し（終了コード 2）、設定ファイルを書かない。

## 標準出力

終了コード 0 のとき結果の JSON、1 のときエラーの JSON（`errors` は自然文の配列）を返す。

- `operation`: `show`（現行設定の表示）か `set`（設定の書き込み）
- `backend`: 処理のあとの値（`auto` か `toc`）。設定ファイルが無いとき、またはキーが無いときは `auto`
- `present`: 処理のあとに、設定ファイルがあるか
- `changed`: 設定ファイルを書いたか。`show` では常に偽。`set` で、指定した値が現在の値と同じなら、書き換えず、偽
- `dlid_format`: 新規発行に使う形式
- `previous`・`previous_dlid_format`: 各項目が変わった場合の変更前の値。それ以外は `null`
- `config_path`: 設定ファイルの置き場（絶対パス）
- `notice`: 書いたときだけ、利用者へ伝える通知の文。書いていないときは `null`

## 仕様の解釈

- 設定ファイルを受理できない（読めない・UTF-8 でない・JSON として解釈できない・オブジェクトでない・定義に無いキーがある・
  値が定義外）ときは、`show` でも `set` でも、原因（ファイルと箇所）を `errors` に入れて 1 を返す。`set` は、
  受理できない設定ファイルを上書きしない。利用者が内容を確かめて直すか、削除する
- 設定ファイルへの書き込みに失敗したときも 1 を返す。旧い設定ファイルは残る

## 終了コード

| code | 意味                                                                                           |
| ---- | ---------------------------------------------------------------------------------------------- |
| 0    | 現行設定の表示、設定の書き込み、現在の値と同じなので書き換えない、のいずれかが完了した         |
| 1    | 区別のないエラー（設定ファイルを受理できない、設定ファイルへの書き込みに失敗した）             |
| 2    | 引数を受理できない（`argparse`。定義外の `--backend` の値を含む）                              |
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
    parser.add_argument("--backend", choices=backend_config.BACKENDS, default=None)
    parser.add_argument("--dlid-format", choices=DLID_FORMATS)
    return parser


def written_notice(saved: backend_config.SaveResult) -> str:
    changes = [
        f"`{key}`: `{before}` → `{after}`"
        for key, before, after in (
            ("backend", saved.previous, saved.backend),
            ("dlid_format", saved.previous_dlid_format, saved.dlid_format),
        )
        if before != after
    ]
    return f"共有設定 `.doc-link/config.json` を変更した（{', '.join(changes)}）"


def execute(args: argparse.Namespace) -> int:
    root = Path(os.path.abspath(args.project_root))
    path = str(backend_config.config_path(root))
    try:
        if args.backend is None and args.dlid_format is None:
            config = backend_config.load(root)
            result = {
                "operation": OPERATION_SHOW,
                "backend": config.backend,
                "dlid_format": config.dlid_format,
                "present": config.present,
                "changed": False,
                "previous": None,
                "previous_dlid_format": None,
                "config_path": path,
                "notice": None,
            }
        else:
            saved = backend_config.save(root, args.backend, args.dlid_format)
            result = {
                "operation": OPERATION_SET,
                "backend": saved.backend,
                "dlid_format": saved.dlid_format,
                "present": saved.present_before or saved.changed,
                "changed": saved.changed,
                "previous": saved.previous if saved.backend != saved.previous else None,
                "previous_dlid_format": (
                    saved.previous_dlid_format
                    if saved.dlid_format != saved.previous_dlid_format else None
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
