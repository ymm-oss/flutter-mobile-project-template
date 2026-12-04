# 同梱した doc-link

移植元は [BlueEventHorizon/doc-link 0.2.3](https://github.com/BlueEventHorizon/doc-link/tree/0.2.3)
（`42c9399b891ff69b3f9b8ea985dbab439a9e0ecc`）。空の doc-db 索引を検索しない修正は
[上流の `2613197`](https://github.com/BlueEventHorizon/doc-link/commit/2613197) に従う。

DLID の認識・抽出・除去の関数は[上流の `679da045`](https://github.com/BlueEventHorizon/doc-link/commit/679da045e5c334ae210e1b5e9d6885962e2e4ab0) に揃えている。このテンプレートでは長短両形式に対応し、末尾の抽出では従来どおり独立した語だけを認識する。書き込み・取消し時の並行編集保護は[上流の `16604e0a`](https://github.com/BlueEventHorizon/doc-link/commit/16604e0a8c52dca8f1dcafbb2665dd437789af60) に基づく。

利用者は `docs-build-index` / `docs-query` を使う。各スキルで使用する内部 CLI を直接確認するときは、
リポジトリルートで `mise run docs:setup` を実行した後、以下の形で起動する。

<!-- cspell:ignore PYTHONPATH -->

```shell
PYTHONPATH="$PWD/.doc-link/scripts" .doc-link/local/venv/bin/python -B -m doc_link.cli.index_docs --help
```

`.doc-link/scripts` を import パスに置けば、Python から `doc_link.cli.<module>.main(argv)` も呼べる。
ファイルパスで CLI を直接実行せず、`-m` でパッケージとして起動する。

| モジュール                                               | 操作                                                     |
| -------------------------------------------------------- | -------------------------------------------------------- |
| `index_docs`                                             | `advance`（初回・再開）、`request`、`deliver`、`submit`  |
| `query_docs`                                             | `prepare`、`collect`、`cleanup`                          |
| `worker_io`                                              | `next <worker-id>`、`answer-file <worker-id> <position>` |
| `embed_dlid`                                             | `plan`、`apply`                                          |
| `check_dlid`、`check_links`、`check_impact`、`check_toc` | 各検査                                                   |
| `resolve_dlid`、`config_backend`、`env_check`            | ID 解決、バックエンド設定、Python 環境確認               |

上流の `plugins/doc-link/scripts/*.py` は共通モジュール（`env_check.py` だけ CLI）、
`plugins/doc-link/skills/*/scripts/*.py` は `cli/`、`plugins/doc-link/agents/*.md` は `.claude/agents/` に対応する。
更新時はソースの版を照合し、相対 import 化、インライン依存宣言の削除、Agent の実行例、
プロジェクト・ブランチ識別の差分を再適用する。

doc-db クライアントは既存の `~/.doc-db/doc-db.yaml` からポートを読みます。doc-db 基盤の検索は、確定 ToC が最新なら同期してから検索します。確定 ToC 自体は書き換えません。
