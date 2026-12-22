---
name: doc-dlid
description: Markdown の文書・見出しの識別子（DLID）を発行・付与・検査・解決し、DLID 索引や参照リンク、変更の影響、参照元を調べるときに使う。
argument-hint: "<操作> [--scope specs|rules|adr または --key] [引数 ...]"
---

# doc-dlid

利用者の依頼に対応する [操作手順](references/operations.md) の節を読む。付与・索引更新・設定変更は、該当の変更を依頼された場合にだけ行う。対象が不明なら確認し、リポジトリ全体に広げない。配置を調べる場合は `doc-resolve-dir` を使う。`.doc_structure.yaml` がない場合の範囲指定は、操作手順を参照する。

現在の worktree のルートで、以下のコマンドに操作と引数を付けて実行する。引数は個別に引用し、ユーザー入力全体をシェルコードとして解釈しない。

```shell
.doc-link/local/venv/bin/python -X utf8 .doc-link/scripts/docs.py
```

Windows の PowerShell では `./.doc-link/local/venv/Scripts/python.exe` を使う。仮想環境がなければ `mise run docs:setup` を案内する。JSON の結果から、完了した範囲とエラー・警告を区別して返す。詳細が必要なら応答で指定された明細を読む。
