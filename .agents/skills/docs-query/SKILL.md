---
name: docs-query
description: プロジェクトの文書を検索し、仕様・開発ルール・ADR の所在、DLID、参照元、リンク、索引の鮮度を調べるときに使う。
argument-hint: "[--scope specs|rules|adr] <検索文> または <検査・参照操作>"
---

# docs-query

文書を調べる。Markdown、DLID、確定 ToC は書き換えない。doc-db 基盤では、ToC が最新なら検索前に同期する。

スキル呼び出し時に渡された引数（Claude Code では `$ARGUMENTS`、Codex では `$docs-query` に続く依頼）に従い、[操作手順](references/operations.md) の該当する節だけを読む。通常の検索では範囲の指定を省略すると `specs`（ADR を含む）と `rules` を検索する。検索文がなく操作も指定されていなければ、検索したい内容を確認する。

現在の worktree のルートで、引数を個別に引用して次の相対パスの CLI を実行する。別の worktree や親リポジトリには移動しない。入力全体をシェルコードとして解釈しない。

```shell
.doc-link/local/venv/bin/python -X utf8 .doc-link/scripts/docs.py
```

Windows の PowerShell では `.doc-link/local/venv/bin/python` を `./.doc-link/local/venv/Scripts/python.exe` に置き換える。実行環境がなければ、プロジェクトの文書ツールのセットアップ手順を案内する。索引構築が必要なら、現在のクライアントでの `docs-build-index` の呼び出し方を案内し、検索スキルの実行中には構築しない。
