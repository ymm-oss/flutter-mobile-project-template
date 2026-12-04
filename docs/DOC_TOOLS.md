---
doc_link_id: dl-s3q1a9
---

# 文書検索と索引構築 dl-vhnhqe

このリポジトリには文書検索・索引構築用のスキルと実行コードが含まれています。forge・doc-link の Claude Code プラグインと `uv` は不要です。

## セットアップ dl-ghcfsd

1. `mise run docs:setup` で固定版の Python と、この worktree 専用の仮想環境を用意します。
2. doc-db を使う場合は、既存の doc-db の設定で起動しておきます。文書ツールは `~/.doc-db/doc-db.yaml` から接続ポートを読みます。doc-db は Embedding 生成と検索のために対象文書や問い合わせを OpenAI に送信することがあり、利用料が発生します。
3. Claude Code では `/docs-build-index` → `/docs-query <検索文>`、Codex では `$docs-build-index` → `$docs-query <検索文>` の順に実行します。Cursor では `docs-build-index` で構築し、`docs-query` で検索するよう依頼します。

Embedding API を使わない場合は、`docs-build-index` に `backend --backend toc` を渡して ToC を選び、その基盤で構築してください。ToC バックエンドでの文書情報生成と検索には、同梱のサブエージェントを使います。Claude Code と Cursor CLI は `.claude/agents/`、Codex は信頼済みプロジェクトの `.codex/agents/` にある定義を使います。いずれも同じ手順と Python CLI を使います。doc-db バックエンドでは文書情報の AI 生成を行わないため、これらのサブエージェントは使いません。

## 操作 dl-68sny8

- `/docs-query <検索文>`: 仕様・ADR と開発ルールを検索します。未構築・古い索引・検索済みの0件は区別して返します。
- `/docs-build-index`: Markdown を変更せず索引を更新します。DLID の不足・重複で除外された文書があれば検査結果を確認してください。整形と DLID 付与も行う場合は明示的に `--prepare-documents` を付けます。DLID 付与だけなら `embed-dlid` を使います。
- DLID の付与で見出しアンカーが変わる場合、旧アンカーを指す相対 Markdown リンクも同じ操作で更新します。対象外の Markdown が参照元なら、そのファイルも変更対象になります。導入時は別 worktree で実行し、既存リンクと索引を確認してください。
- 仕様、ルール、ADR のいずれかに限定するには、`--scope specs`、`--scope rules`、`--scope adr` を指定します。ADR 専用の索引は `specs` と別キーです。通常構築には `specs` に含まれる ADR が入り、ADR 専用索引は別途指定したときだけ構築します。
- リンク、DLID、影響範囲、ToC 鮮度の検査や、汎用文書・索引の管理も、この2つのスキルの操作として使えます。[検索と参照操作](../.agents/skills/docs-query/references/operations.md)、[索引構築と管理](../.agents/skills/docs-build-index/references/operations.md) を参照してください。
- 設定外のディレクトリを `build --key <独立キー> --dirs <ディレクトリ>` で索引化でき、`check-links --key changed --paths <ファイル>` で単一ファイルを検査できます。`specs`、`rules`、`adr` は対応する `--scope` の索引キーです。

文書の対象は [`.doc_structure.yaml`](../.doc_structure.yaml) が正本です。文書・共有する確定 ToC・文書情報は対応する変更を一緒に確認してください。`.doc-link/local/` は作業ツリー専用で Git 管理外です。仮想環境・作業ファイルは再生成できますが、接続先の doc-db のデータと汎用文書の登録一覧は保持してください。文書ツールは `.temp/` を使いません。

doc-db の KEY は Git リモートごと、series はブランチごとです。これは上流 doc-link の `owner.repo`・worktree 単位の識別方式とは異なります。リモートがない場合は `.doc-link/local/project-id` に保存した ID を使います。同じリモート・同じブランチへの同期は一つの clone が担当してください。上流や古い KEY/series は自動で移行しません。このリポジトリの識別方式で再同期してください。

## 更新と検証 dl-136prb

doc-link の機能に関する要件定義・設計の正本は doc-link 本体のリポジトリにあります。参照先と、このテンプレートで採用している DLID 仕様は [仕様の正本](../.doc-link/README.md#仕様の正本) を参照してください。

実行コードは `.doc-link/scripts/` に集約しています。上流を更新するときは、forge のディレクトリ解決、doc-link の CLI・共通コード・Agent、doc-db の API と管理コマンドの差分を確認してください。いずれかを更新したら、検索・構築・管理操作と両バックエンドを再検証します。

`mise run docs:test` は、MCP テストダブルを使い、構築・検索・管理操作と失敗時の挙動を検証します。文書ツールに関連する変更では PR とマージキューでも実行します。

クライアント側の日本語検索を再確認するには、一時 clone で ToC を選び、日本語見出しのあるサンプル文書を `docs-build-index --scope specs --prepare-documents` で索引化します。`docs-query --scope specs` に日本語で検索文を渡し、該当の見出しと日本語の関連理由が返ることを確認します。Codex では、構築時に `toc-updater`、検索時に `query-worker` が起動したことも確認します。Claude Code で回答の書き込み確認が出る場合、対象は `.doc-link/local/work/query-docs/` 内の `*.submission-*.json` です。非対話実行で事前に許可する場合は、[Claude Code のパスルール](https://code.claude.com/docs/en/permissions#how-path-patterns-match)に従い、このファイルに限定した `Edit` ルールを使います。

Codex CLI 0.173.0 で非対話検証を行う場合は通常の `codex exec` を使います。この版では `--ephemeral` を付けると、サブエージェントの起動時に親セッションの履歴を取得できず、失敗することを確認しています。
