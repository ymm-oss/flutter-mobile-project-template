# 汎用文書・doc-db 管理 CLI

プロジェクトルートで `mise run docs:setup` 済みの場合、`.doc-link/local/venv/bin/python .doc-link/scripts/admin/doc_db_ops.py` を使用する。引数は `[--project-root DIR] [--timeout SECONDS] FAMILY ACTION ...`。`--project-root` を省略するとこの CLI を置いたリポジトリのルートになる。ファイル引数の相対パスはコマンドの実行ディレクトリ基準。

<!-- cspell:ignore rerank -->

| `FAMILY ACTION`       | 引数                                                                                                                    | 処理                                                                                            |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `generic add`         | `PATH [PATH ...] [--exts .md,.markdown,.txt] [--start-only] [--wait SECONDS]`                                           | ファイルを登録する。ディレクトリのみ拡張子で再帰フィルター。                                    |
| `generic list`        | なし                                                                                                                    | manifest 上の登録一覧と、現在存在しないファイルの件数を表示する。通信しない。                   |
| `generic remove`      | `PATH [PATH ...] [--start-only] [--wait SECONDS]`                                                                       | ファイルまたはディレクトリ配下を登録解除する。実ファイルは削除しない。                          |
| `generic resync`      | `[--start-only] [--wait SECONDS]`                                                                                       | manifest を再同期する。manifest が未作成の場合、サーバーは変更しない。                          |
| `generic sync-status` | `--job-id ID`                                                                                                           | 現在の同期ジョブ状態を 1 回取得する。                                                           |
| `generic query`       | `--query TEXT [--mode all\|rerank\|emb\|lex\|grep\|hybrid] [--top-n N] [--literal TERM ...] [--fallback-term TERM ...]` | 現在のプロジェクト・ブランチの汎用索引を検索する。既定は `all`・`20`。                          |
| `db list`             | なし                                                                                                                    | 有効な KEY・series・件数・更新日時などを表示する。                                              |
| `db trashed`          | なし                                                                                                                    | ゴミ箱の KEY・残り秒数などを表示する。                                                          |
| `db trash`            | `--key KEY`                                                                                                             | `db list` にある KEY をゴミ箱へ移す。保持期限後はサーバーが削除する。                           |
| `db restore`          | `--key KEY`                                                                                                             | `db trashed` にある KEY を復元する。                                                            |
| `db delete-series`    | `--key KEY [--key KEY ...] --series SERIES`                                                                             | `db list` にある KEY 内の指定 series を削除する。他 series に紐づかないデータは物理削除される。 |

`--literal` と `--fallback-term` はそれぞれ複数回指定できる。簡易検索に切り替わった場合は、検索語・引用語・`--literal` と `--fallback-term` を大小文字を無視して照合し、一致語の種類数と出現数で並べる。文脈に応じた日英対訳や略語は、呼び出し側から `--fallback-term` へ渡せる。未同期・ゴミ箱・doc-db 検索の正常な 0 件では切り替えない。

接続先は既存の `~/.doc-db/doc-db.yaml` のポートです。汎用文書は通常索引とは別のプロジェクト単位の KEY を使い、登録一覧は `.doc-link/local/` にブランチごとに保存します。旧固定キーの登録は自動で引き継がないため、必要なファイルを新しいキーへ登録し直してください。

同期は manifest 全体を送信し、サーバーがジョブを受理した後に manifest を保存する。消えたファイルは同期の際に外す。`--start-only` を指定したときは、`generic sync-status` で完了と文書ごとのエラーを確認する。未完了ジョブがあれば新しい同期を投入しない。同期が失敗した場合、原因を直して `generic resync` を実行する。KEY をゴミ箱に移しても manifest は残り、ゴミ箱保持中は復元が必要。

管理対象は現在のプロジェクトの KEY に限る。KEY のゴミ箱操作はその KEY の全ブランチに作用する。管理コマンドの KEY・series は Git のブランチ名やパスから推測せず、サーバーの一覧の値をそのまま指定する。複数 KEY を指定した削除では、どれかの KEY が存在しなければ変更しない。既知の KEY で対象 series が既にない場合は `not_present` として報告する。

JSON は標準出力、待機中の進捗は標準エラー出力。終了コードは `0` 成功（フォールバック・同期受付・変更不要を含む）、`1` 入力・MCP・管理操作の失敗、`2` コマンド構文エラー、`3` 汎用索引が未同期またはゴミ箱状態、`4` 受付後の同期エラー・タイムアウト・部分失敗。

## 上流と検証

[doc-db v0.5.2](https://github.com/BlueEventHorizon/doc-db-mcp-server/tree/v0.5.2) の `build-doc-db`、`query-doc-db`、`manage-db-indexes`、`delete-db-series` と Rust サーバーを照合した。ローカル実装では、個人スコープの manifest と既定ポートを廃止し、KEY・series を推測する管理操作を実際のサーバー一覧に基づく明示操作に変えた。上流を更新するときは MCP ツール名・引数・結果・エラーコードと、上記スキルの操作対応を再確認する。

`mise exec -- python -m unittest discover -s .doc-link/scripts/admin -v` で統合テストを実行できる。モック MCP を使い、外部 Embedding API は呼ばない。
