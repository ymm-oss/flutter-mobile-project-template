---
name: docs-build-index
description: プロジェクトの文書索引を構築・更新し、DLID の発行・付与や doc-db の索引管理を行うときに使う。
argument-hint: "[--scope specs|rules|adr] または <管理操作>"
---

# docs-build-index

スキル呼び出し時に渡された引数（Claude Code では `$ARGUMENTS`、Codex では `$docs-build-index` に続く依頼）に従い、[操作手順](references/operations.md) の該当する節だけを読む。通常の構築では範囲の指定を省略すると `specs`（ADR を含む）と `rules` を更新する。索引や series を削除する管理操作は、通常の構築から呼ばない。

現在の worktree のルートで、引数を個別に引用して次の相対パスの CLI を実行する。別の worktree や親リポジトリには移動しない。入力全体をシェルコードとして解釈しない。

```shell
.doc-link/local/venv/bin/python -X utf8 .doc-link/scripts/docs.py
```

Windows の PowerShell では `.doc-link/local/venv/bin/python` を `./.doc-link/local/venv/Scripts/python.exe` に置き換える。実行環境がなければ、プロジェクトの文書ツールのセットアップ手順を案内する。CLI の終了コードだけでなく、対象ごとの応答と処理段階を確かめる。
