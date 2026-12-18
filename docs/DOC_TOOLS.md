---
doc_link_id: dl-s3q1a9
---

# 文書の配置・検索・変更検出 <!-- dl-vhnhqe -->

## できること <!-- dl-p73070 -->

要件・設計・開発ルールが増えると、人も AI も、作業前に読むべき文書や、変更後に見直すべき参照を見落としやすくなります。文書ツールは、必要な根拠を探し、変更の影響を確認するための手がかりを返します。

- **置き場所が分かる**：要件・設計・開発ルールなど、文書の種類に応じて置き場所を確認できます。
- **知りたいことから探せる**：ファイル名や本文の表現を知らなくても、関連する仕様や判断を探せます。
- **根拠までたどれる**：文書や見出しに付けた識別子（DLID）で、参照先を特定できます。
- **更新を見落としにくい**：内容ハッシュの差から、索引の更新が必要な文書や、見直し候補となる参照元を見つけられます。

## 仕組み <!-- dl-xv8q03 -->

この仕組みは、文書の配置を定める設定、文書を識別して索引を管理するスキル、意味の近い文書を探す検索サーバーを組み合わせています。

| 構成要素                                                            | 責務                                                                                                                                                                                                                                           |
| ------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 文書の配置ルール（[`.doc_structure.yaml`](../.doc_structure.yaml)） | 要件・設計・ADR・開発ルールなど、文書の種類ごとに置き場所と索引の対象範囲を定めます。                                                                                                                                                          |
| 文書を識別・参照するスキル                                          | `docs-build-index` は索引を構築し、明示された場合に文書・見出しへ識別子（DLID）を付けます。`docs-query` は検索結果を文書・見出しに結び付け、リンクや索引の鮮度も確認できます。`doc-resolve-dir` は設定に従って置き場所や対象範囲を解決します。 |
| セマンティック検索サーバー（doc-db）                                | MCP 経由で文書の同期と検索を受け付けます。本文と問い合わせを意味を表すベクトル（Embedding）に変換して比較するため、表現が違っても関連する文書を探せます。                                                                                      |

```mermaid
flowchart LR
    Layout["配置ルール"] -->|対象を決める| Skills["文書スキル"]
    User["利用者"] -->|構築・検索を依頼| Skills
    Skills -->|"MCP で同期・検索"| DB["doc-db<br/>セマンティック検索"]
    Skills -->|サーバーなしで検索| ToC["ToC<br/>確定索引と AI クライアント"]
    Skills -->|関連する文書・見出しを返す| User
```

確定索引（ToC）は、対象文書や見出しなどを記録した索引です。doc-db を使う場合も確定索引を使って同期対象と鮮度を管理します。doc-db を導入しない場合は、確定索引を AI クライアントのサブエージェントが検索する ToC モードを選べます。

### 文書の配置ルール <!-- dl-a803hd -->

リポジトリ直下の [`.doc_structure.yaml`](../.doc_structure.yaml) は、文書の置き場所と索引の対象範囲を定める設定です。`rules` では `docs/` 配下から仕様書や参考資料のディレクトリを除き、開発ルールを対象にします。`specs` では機能ごとに要件・設計・ADR などの置き場所を定め、実装計画は検索対象から外します。`doc-resolve-dir` はこの設定を読み、新しい文書の作成先や既存文書を探す範囲を案内します。

### 文書を識別・参照するスキル <!-- dl-b720c4 -->

ファイル名や見出しが変わっても、同じ DLID で文書や節を追跡できます。例えば、設計書から要件の節を参照しておくと、その要件が変わったときに、見直し候補となる設計書を特定できます。`docs-build-index` は文書と見出しを索引に登録し、`docs-query` は関連する文書や参照元を探します。参照先の有無や内容ハッシュの差はツールが確認し、設計の修正が必要かどうかは、人や AI が文脈を読んで判断します。

## 操作 <!-- dl-68sny8 -->

初めて使う場合は [セットアップ](#セットアップ) を済ませ、`docs-build-index` で索引を構築してから、`docs-query` に「API エラーはどの層で処理するか」のように、知りたいことを文章で渡します。検索結果から関連する仕様・判断・ルールの見出しを開いて、根拠を確認できます。索引が古いと案内されたら、対象を確認して更新してから検索し直します。

| クライアント | 構築と検索の呼び出し方                                     |
| ------------ | ---------------------------------------------------------- |
| Claude Code  | `/docs-build-index`、`/docs-query <検索文>`                |
| Codex        | `$docs-build-index`、`$docs-query <検索文>`                |
| Cursor       | `docs-build-index` で構築、`docs-query` で検索するよう依頼 |

- 文書の置き場所や検索対象を調べるには、`docs-query` に `resolve-dir search-dirs category=specs` などを渡します。検索先と除外条件を確認できます。
- `/docs-query <検索文>`: 仕様・ADR と開発ルールを検索します。未構築・古い索引・検索済みの0件は区別して返します。doc-db がリランクできなかった場合は、並べ替え前の結果を返さず失敗を報告します。
- `/docs-build-index`: Markdown を変更せず索引を更新します。DLID の不足・重複で除外された文書があれば検査結果を確認してください。整形と DLID 付与も行う場合は明示的に `--prepare-documents` を付けます。DLID 付与だけなら `embed-dlid` を使います。
- 新しく付与するセクション ID は見出し末尾の HTML コメントに書くため、通常は見出しアンカーが変わりません。既存の平文形式も読めます。旧形式の ID の再発行などでアンカーが変わる場合は、付与対象外も含め、相対 Markdown リンクを同じ操作で更新します。
- 仕様、ルール、ADR のいずれかに限定するには、`--scope specs`、`--scope rules`、`--scope adr` を指定します。ADR 専用の索引は `specs` と別キーです。通常構築には `specs` に含まれる ADR が入り、ADR 専用索引は別途指定したときだけ構築します。
- リンク、DLID、影響範囲、ToC 鮮度の検査や、汎用文書・索引の管理も、この2つのスキルの操作として使えます。[検索と参照操作](../.agents/skills/docs-query/references/operations.md)、[索引構築と管理](../.agents/skills/docs-build-index/references/operations.md) を参照してください。
- 設定外のディレクトリを `build --key <独立キー> --dirs <ディレクトリ>` で索引化でき、`check-links --key changed --paths <ファイル>` で単一ファイルを検査できます。`specs`、`rules`、`adr` は対応する `--scope` の索引キーです。

文書の対象は [`.doc_structure.yaml`](../.doc_structure.yaml) が正本です。文書・共有する確定 ToC・文書情報は対応する変更を一緒に確認してください。`.doc-link/local/` は作業ツリー専用で Git 管理外です。仮想環境・作業ファイルは再生成できますが、接続先の doc-db のデータと汎用文書の登録一覧は保持してください。文書ツールは `.temp/` を使いません。

doc-db の KEY は Git リモートと索引キーで決まり、series はブランチごとに分かれます。リモートがない場合は `.doc-link/local/project-id` に保存した ID を使います。同じリモート・同じブランチへの同期は一つの clone が担当してください。

## セットアップ <!-- dl-ghcfsd -->

新しい clone・worktree では、リポジトリルートで `mise bs` を実行し、続けて `mise run docs:setup` で固定版 Python と作業ツリー専用の仮想環境を用意します。スキルは同梱済みなので、別途インストールする必要はありません。

**doc-db をローカル推論で使う（Apple Silicon Mac）**

1. [doc-db 公式の Homebrew インストール手順](https://github.com/BlueEventHorizon/doc-db-mcp-server#homebrew推奨)に従い、doc-db をインストールします。既存の Homebrew 版が使える場合は再インストール不要です。
2. [公式のローカル推論の初回起動手順](https://github.com/BlueEventHorizon/doc-db-mcp-server#ローカル推論で初回起動するapple-silicon-mac)に従い、設定例の配置、TEI の導入、モデルの取得を行います。既存の `~/.doc-db/doc-db.yaml` は上書きしません。モデルの取得にはネットワーク接続が必要ですが、ローカル推論での同期・検索に OpenAI API キーは不要です。
3. `doc-db provider get` が `local` であることを確認します。切り替える場合は `doc-db provider set local` の後に再起動します。起動ログでローカル推論が選ばれ、接続を受け付けたことを確認します。TEI は doc-db が起動するため、別に起動する必要はありません。既存のローカル推論サーバーが稼働していれば、そのまま利用できます。
4. `docs-build-index` に `backend --backend auto` を渡し、`docs-query` の `db list` で接続を確認します。文書ツールは `~/.doc-db/doc-db.yaml` の `server.port` を読み、同じ Mac の doc-db に接続します。AI クライアントへの MCP 登録は不要です。一覧の取得だけでは同期・検索を確認できないため、実際に試す場合は [手動検証](#更新と検証) の手順を使います。

文書ツール側の `backend --backend auto` は検索基盤の選択、doc-db 側の `provider set local` は推論方式の選択です。Mac 上でサーバーが動いているだけでは、ローカル推論とは限りません。[OpenAI を使う構成](https://github.com/BlueEventHorizon/doc-db-mcp-server#2-推論方式の選択)とはデータベースが分かれ、索引は自動移行しません。

**doc-db を使わず ToC で検索する**

`docs-build-index` に `backend --backend toc` を渡します。doc-db と Embedding API は不要ですが、索引の文書情報の生成と検索には AI クライアントのサブエージェントを使います。Claude Code と Cursor CLI は `.claude/agents/`、Codex は信頼済みプロジェクトの `.codex/agents/` にある定義を使います。

## 更新と検証 <!-- dl-136prb -->

文書を更新したら、`check-toc` で索引の鮮度を調べ、必要に応じて対象の索引を再構築します。文書や見出しへの参照を変更した場合は `check-links`、変更の影響を受ける参照を調べる場合は `check-impact` を使います。

**自動テスト**

`mise run docs:test` は、構築・検索・DLID とリンクの検査・管理操作・障害からの復旧を確認します。doc-db は MCP テストダブルを使い、ToC のサブエージェントの回答も固定値で再現します。実サーバー、モデル、API キーは不要です。実サーバーへの同期や各クライアントでのスキル起動は、次の手動検証で確認します。

**手動検証**

1. 検証用の clone または worktree を作り、既存索引と区別できる検証専用ブランチに切り替えてセットアップします。`docs/specs/sample/requirements/sample.md` を作り、見出し `# 模型の運搬` と `## 綿で包む手順`、本文「模型を綿で包み、ふた付きの箱に入れて運ぶ。」を記載します。実文書や共有索引はテスト対象にしません。
2. **ToC の構築と検索**：`docs-build-index` で `backend --backend toc` を実行し、次に `--key test-toc --paths docs/specs/sample/requirements/sample.md --prepare-documents` で構築します。DLID が付き、`toc-updater` の提出を受けて ToC が確定したことを確認します。`docs-query` に同じ `--key` と `--paths` を付けて「模型は何で包むか」を検索し、`query-worker` の回答が回収され、対象パス・見出し・日本語の関連理由が返ることを確認します。
3. **doc-db の同期と検索**：ローカル推論で起動したことを確認し、`docs-build-index` で `backend --backend auto` に戻します。同じ文書を `--key test-local --paths docs/specs/sample/requirements/sample.md` で構築します。`--prepare-documents` は付けず、Markdown が変わらないこと、`backend: doc-db` で同期状態が `synced`、同期失敗が0件であることを確認します。`docs-query` で同じキー・パス・検索文を渡し、doc-db の検索結果に対象文書と見出しが含まれることを確認します。`docs-query` の `db list` で、検証専用の KEY とブランチ名の series を照合します。
4. **明示対象と空の索引**：`docs-query` に `check-links --key changed --paths docs/specs/sample/requirements/sample.md` を渡し、検査対象が1件になることを確認します。検証用の空ディレクトリを `build --key test-empty --dirs <空ディレクトリ>` で構築し、同じキーとディレクトリを指定して検索し、エラーではなく0件になることを確認します。
5. **後片付け**：テスト用の索引を片付ける場合は、`db list` で対象 KEY と series を照合し、検証専用と確認できたものだけを操作します。

Cursor のサンドボックスから `.dart_tool` などが読めず `--prepare-documents` が停止する場合があります。その場合は検証用作業ツリーの通常のターミナルで `.doc-link/local/venv/bin/python -X utf8 .doc-link/scripts/docs.py embed-dlid --key test-toc --paths docs/specs/sample/requirements/sample.md` を実行し、Cursor 側は `--prepare-documents` を外して構築・検索を検証します。

Claude Code で回答の書き込み確認が出る場合、対象は `.doc-link/local/work/query-docs/` 内の `*.submission-*.json` です。非対話実行で事前に許可する場合は、[Claude Code のパスルール](https://code.claude.com/docs/en/permissions#how-path-patterns-match)に従い、このファイルに限定した `Edit` ルールを使います。

Codex CLI 0.173.0 で非対話検証を行う場合は通常の `codex exec` を使います。この版では `--ephemeral` を付けると、サブエージェントの起動時に親セッションの履歴を取得できず、失敗することを確認しています。
