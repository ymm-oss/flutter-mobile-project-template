# 文書ツール

このディレクトリには `docs-query` と `docs-build-index` が使う Python 実装を置いています。使い方は [文書の配置・検索・変更検出](../docs/DOC_TOOLS.md) を参照してください。

## 仕様の正本

doc-link の機能に関する要件定義・設計の正本は、上流の [BlueEventHorizon/doc-link](https://github.com/BlueEventHorizon/doc-link) にある[要件定義書](https://github.com/BlueEventHorizon/doc-link/tree/main/docs/specs/requirement)と[設計書](https://github.com/BlueEventHorizon/doc-link/tree/main/docs/specs/design)です。このテンプレートでは、その実装を取り込み、プロジェクト固有の使い方と上流との差分を記録します。共通仕様を変更するときは上流で提案し、合意した仕様を両方に反映します。

DLID の仕様は、doc-link 本体の[文書 ID の要件定義書](https://github.com/BlueEventHorizon/doc-link/blob/0.2.5/docs/specs/requirement/REQ-002_document-id.md)と[文書内容ルールの設計書](https://github.com/BlueEventHorizon/doc-link/blob/0.2.5/docs/specs/design/DES-008_content-rules.md)を参照してください。このテンプレートは [doc-link 0.2.5 の短縮形式](https://github.com/BlueEventHorizon/doc-link/pull/38) に準拠します。

新版の差分比較・取り込み判断・回帰検証は、[doc-link 本体の変更を取り込む手順](scripts/doc_link/README.md) にまとめています。

## セットアップ

リポジトリルートで `mise run docs:setup` を実行すると、`.doc-link/local/venv/` が作成されます。[`requirements.txt`](requirements.txt) は、Markdown 解析に使う `markdown-it-py` とその依存パッケージのバージョンと配布ファイルのハッシュを固定するためのファイルです。doc-db のインストールには使いません。

## ディレクトリ構成

<!-- cspell:ignore tocs -->

| パス（`.doc-link/` からの相対パス）                       | 内容と扱い                                                                                                                |
| --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `requirements.txt`                                        | Python の依存一覧。セットアップが使用する。Git で管理する。                                                               |
| `scripts/docs.py`、`scripts/resolve_doc_structure.py`     | スキルから呼ぶ共通 CLI と、ルートにある `.doc_structure.yaml` のリゾルバ。Git で管理する。                                |
| `scripts/doc_link/`、`scripts/admin/`、`scripts/runtime/` | 順に、索引・検索・検査の実装、共有 doc-db の索引管理、Python 環境のセットアップと起動。Git で管理する。                   |
| `tests/`                                                  | 公開 CLI などの回帰テスト。`mise run docs:test` で実行する。Git で管理する。                                              |
| `config.json`                                             | 検索基盤と DLID 発行形式の共有設定。Git で管理できる。                                                                    |
| `documents/`、`tocs/`                                     | 索引構築で生成する文書情報と確定 ToC。共有する場合は対象文書と一緒に Git で管理する。初回構築までは存在しないことがある。 |
| `local/`                                                  | 作業ツリーごとの実行環境・作業ファイル・ローカル設定。必要に応じて作られ、Git 管理外。                                    |

このディレクトリの外では、ルートの `.doc_structure.yaml` が文書の対象範囲を定義します。スキルの入口は `.agents/skills/`、文書情報生成・検索の担当定義は `.claude/agents/`（Claude Code・Cursor CLI）と `.codex/agents/`（Codex）にあります。

## DLID の形式

文書・見出し・参照では、`DLID-` + 12文字と `dl-` + 6文字の両方を認識します。既存の長形式 ID は変更しません。試験版の `d~` は非対応なので、別の作業ツリーで発行済みの場合は ID・参照・アンカーを揃えてから索引を再構築してください。

新規発行は短形式が既定です。`backend --dlid-format long` で `.doc-link/config.json` の共有設定を長形式に変更できます。短形式に戻すには `backend --dlid-format short` を実行してください。検索基盤と発行形式は、片方を変更してももう片方は保持されます。`dl-` に対応していない利用環境と文書を共有する場合は、すべての利用環境を更新するまで長形式で運用してください。

どちらの形式でも、新規候補は作業ツリー内の Markdown（`--all` と同じ走査範囲に、明示した付与対象を加えた範囲）の既存 ID と、同じ発行計画で採用済みの ID に照合します。一致した場合は候補だけを引き直します。照合専用の文書が読めない場合は警告し、読めた範囲で照合します。別ブランチで同時発行した ID はマージ結果に対する `check-dlid --all` で検査してください。

新しいセクション ID は、見出しの末尾に HTML コメント（例: `## 概要 <!-- dl-0123ab -->`）として書きます。旧形式の平文も読めます。通常の付与では既存 ID の表記を変えず、文書 ID は引き続き frontmatter に書きます。

## `local/` の中身と削除の影響

`local/` は clone 直後には不要ですが、文書ツールのセットアップや実行時には使います。ここには doc-db の実行ファイルや DB 本体を置きません。doc-db を使う場合は、既存サーバーへ接続します。

| パス（`local/` からの相対パス）        | 用途と削除の影響                                                                                                                                                          |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `venv/`、`venv.lock`                   | Python 仮想環境とセットアップの排他ロック。ツールとセットアップを停止した状態なら削除できる。次の利用前に `mise run docs:setup` を実行する。                              |
| `work/`、`active-build`、`writer.lock` | 検査結果の明細、検索・構築の途中データ、構築予約、更新の排他ロック。処理中は削除しない。不要な明細は削除できる。中断した構築を破棄する場合は先に `abandon-build` を使う。 |
| `tests/`                               | 自動テストの一時リポジトリや作業領域。テスト実行中でなければ削除できる。                                                                                                  |
| `project-id`                           | Git リモートがない場合に doc-db の KEY を決めるための ID。削除すると次回は別の KEY になる。既存の索引を使い続ける場合は保持する。                                         |
| `generic-docs-*.json` と対応するロック | 汎用文書の登録一覧と同期ジョブの記録。登録を維持する場合は JSON を保持する。削除しても doc-db 側のデータは消えない。                                                      |

`relocation-check/` や `relocation-*.json` がある場合は、過去の手動検証で作ったコピー・結果で、通常のツール実行には使いません。

## 同梱した doc-link のライセンス

移植元は [doc-link 0.2.3](https://github.com/BlueEventHorizon/doc-link/tree/0.2.3) です。以下は[上流のライセンス本文](https://github.com/BlueEventHorizon/doc-link/blob/42c9399b891ff69b3f9b8ea985dbab439a9e0ecc/LICENSE)です。

<!-- cspell:ignore terada -->

```text
MIT License

Copyright (c) 2025 k_terada

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
