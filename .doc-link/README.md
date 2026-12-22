# 文書ツール

このディレクトリには `doc-dlid` と `doc-resolve-dir` が使う Python 実装を置いています。使い方は [文書の配置・識別・変更検出](../docs/DOC_TOOLS.md) を参照してください。

## 仕様の正本

このテンプレートは、上流の [BlueEventHorizon/doc-link](https://github.com/BlueEventHorizon/doc-link) の実装のうち、DLID と文書配置に関する機能を使います。共通の要件定義・設計は上流の[要件定義書](https://github.com/BlueEventHorizon/doc-link/tree/main/docs/specs/requirement)と[設計書](https://github.com/BlueEventHorizon/doc-link/tree/main/docs/specs/design)を参照してください。テンプレート固有の使い方と差分はこのリポジトリに記録します。

DLID の仕様は、doc-link 本体の[文書 ID の要件定義書](https://github.com/BlueEventHorizon/doc-link/blob/0.2.5/docs/specs/requirement/REQ-002_document-id.md)と[文書内容ルールの設計書](https://github.com/BlueEventHorizon/doc-link/blob/0.2.5/docs/specs/design/DES-008_content-rules.md)を参照してください。このテンプレートは [doc-link 0.2.5 の短縮形式](https://github.com/BlueEventHorizon/doc-link/pull/38) に準拠します。

新版の差分比較・取り込み判断・回帰検証は、[doc-link 本体の変更を取り込む手順](scripts/doc_link/README.md) にまとめています。

## セットアップ

リポジトリルートで `mise run docs:setup` を実行すると、`.doc-link/local/venv/` が作成されます。[`requirements.txt`](requirements.txt) は、Markdown 解析に使う `markdown-it-py` とその依存パッケージのバージョンと配布ファイルのハッシュを固定するためのファイルです。

## ディレクトリ構成

| パス（`.doc-link/` からの相対パス）                   | 内容と扱い                                                                     |
| ----------------------------------------------------- | ------------------------------------------------------------------------------ |
| `requirements.txt`                                    | セットアップが使う Python の依存一覧。                                         |
| `scripts/docs.py`、`scripts/resolve_doc_structure.py` | 共通 CLI と、ルートにある `.doc_structure.yaml` のリゾルバ。                   |
| `scripts/doc_link/`、`scripts/runtime/`               | DLID 操作・リンク検査の実装と、Python 環境のセットアップ・起動。               |
| `tests/`                                              | 公開 CLI などの回帰テスト。`mise run docs:test` で実行する。                   |
| `config.json`                                         | DLID 発行形式とシンボリックリンクの扱いの設定。                                |
| `documents/`、`scopes/`                               | 文書ごとの DLID 索引と、キーごとの処理範囲の記録。初回実行前はない場合がある。 |
| `local/`                                              | 作業ツリーごとの実行環境・作業ファイル。必要に応じて作られ、Git 管理外。       |

ルートの `.doc_structure.yaml` が文書の置き場所と既定の処理範囲を定義します。スキルの入口は `.agents/skills/` にあります。

範囲を指定するには、`--scope`、または `--key` とファイル・ディレクトリを渡します。範囲を記録済みなら `--key` だけで再利用できます。除外は直接指定したファイルにも適用します。シンボリックリンクは既定ではたどりません。旧索引は、対象を指定し直して `index-dlid` で新たに構築してください。ローカルで `.doc-link/config.json` に旧設定の `backend` を残している場合は、その項目だけを取り除いてください。

## DLID の形式

文書・見出し・参照では、`DLID-` + 12文字と `dl-` + 6文字の両方を認識します。既存の長形式 ID は変更しません。試験版の `d~` は非対応なので、別の作業ツリーで発行済みの場合は ID・参照・アンカーを揃えてから索引を再構築してください。

新規発行は短形式が既定です。`config --dlid-format long` で `.doc-link/config.json` の設定を長形式に変更できます。短形式に戻すには `config --dlid-format short` を実行してください。`dl-` に対応していない利用環境と文書を共有する場合は、すべての利用環境を更新するまで長形式で運用してください。

どちらの形式でも、新規候補は対象文書と登録済みの範囲にある既存 ID、および同じ発行計画で採用済みの ID に照合します。一致した場合は候補だけを引き直します。登録済みの範囲をまたいで重複を検査するには、範囲を指定せず `check-dlid` を実行します。

新しいセクション ID は、見出しに空白を挟まず HTML コメント（例: `## 概要<!-- dl-0123ab -->`）として付けます。旧形式の平文や、コメントの前に空白がある旧表記も読めます。通常の付与では既存 ID の表記を変えず、文書 ID は引き続き frontmatter に書きます。

## `local/` の中身と削除の影響

| パス（`local/` からの相対パス） | 用途と削除の影響                                                                                                     |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `venv/`、`venv.lock`            | Python 仮想環境とセットアップの排他ロック。ツールを停止してから削除し、再利用前に `mise run docs:setup` を実行する。 |
| `work/`、`writer.lock`          | 検査結果の明細と書き込みの排他ロック。処理中は削除しない。                                                           |
| `tests/`                        | 自動テストの作業領域。テスト実行中でなければ削除できる。                                                             |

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
