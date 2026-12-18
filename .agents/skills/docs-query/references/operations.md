# 検索と参照操作

## 文書検索

`query --task='<検索文>' [--scope specs|rules|adr]` を実行する。対象を複数指定するときは `--scope` を繰り返す。検索文には文書を特定するための情報だけを渡し、実装や編集の指示を混ぜない。

独立した索引を検索する場合は、構築時と同じ `--key` と対象指定、同じ `--target-file`、または `--all` を渡す。`--scope` とは併用しない。

- `docdb_result`: `documents` と、キー・版・鮮度・検索基盤・件数制限・未対応の結果・警告を返す。`maybe` を `yes` に読み替えない。
- `invoke_query_worker`: 応答の `workers` ごとに `query-worker` を起動し、担当識別値だけを渡す。Claude Code ではフォアグラウンドの Agent、Codex では `.codex/agents/` の同名カスタムサブエージェントを使う。全員の完了を待って `collect --search-id <ID>` を実行する。起動できない場合や中止時は、稼働中の担当が終了してから `cleanup --search-id <ID>` を実行する。
- `initial_build_required`: 未構築の対象ごとに `docs-build-index` を案内する。既定範囲または `--scope` で検索した場合は、未構築の範囲の `--scope` を渡す。明示的に検索対象を指定した場合は、元の `--key` と対象・除外の指定、元の `--target-file`、または `--all` をそのまま渡す。構築後に検索をやり直す場合は `--choice rebuild` を付けない。
- `rebuild_required`: 対象、理由と規模を示し、CLI が返した `target_file` を `docs-build-index --target-file <返されたパス>` に渡すよう案内する。`--scope` や他の対象指定は併用しない。再構築後は `query --task='…' --choice rebuild --target-file <返されたパス>` を使用する。
- `confirm_rebuild`: 規模を示し、古い ToC で続けるか確認する。選択された場合に限り、対象を一つに絞り `--choice existing` で再実行し、その結果が古い可能性を明記する。再構築する場合は `rebuild_required` と同じく、応答の `target_file` を使う。
- `confirm_docdb_startup` / `docdb_startup_failed` / `docdb_failed`: 返された原因・選択肢を示す。既存の doc-db の起動手順を案内し、利用者の選択なしで既定を切り替えない。再実行は対象を一つに絞る。

Codex ではサブエージェントの同時起動枠を超えないように割り当てを順に処理してよい。完了したサブエージェントを閉じてから次を起動し、割り当て自体は変更しない。

各キーの結果は別々に扱う。正常な検索の 0 件と、未構築・確認待ち・失敗を区別し、片方しか完了しなければ部分結果と明示する。結果のパスを使用する前に現在の worktree に実在することを確かめる。

## 検査・解決

- `check-dlid` / `check-links` / `check-toc` / `check-impact`: `--scope` または明示的な対象指定を受け取る。単一ファイルのリンク検査は `check-links --key changed --paths <ファイル>`。ディレクトリ・除外・全件の指定には `--dirs`・`--exclude`・`--all` を使える。件数を示し、詳細が必要なときだけ応答が示す明細を読む。修正が必要でも、このスキルでは書き込まない。
- `resolve-dlid <DLID>...`: 現在のパス、セクションやアンカー、解決できなかったものを区別して返す。
- `find-referrers --dlids <DLID>...`: 正式な参照の定義を実際に使う箇所を現行の Markdown から探す。`--scope` や明示対象を指定でき、索引は不要。件数を示し、必要なら `detail_path` から文書・行・節を確認する。未使用の定義や通常のインラインリンクは対象外で、参照先が有効かは `check-links` で確認する。
- `resolve-dir <doc-resolve-dir の引数>`: 内部スキル `doc-resolve-dir` を呼ぶ。
- `backend`: 現在のバックエンド設定を表示する。

## doc-db 参照

`db list` は索引一覧、`db trashed` はゴミ箱の一覧を表示する。`db generic query --query='<検索文>'` と `db generic list` はプロジェクトの汎用文書用。`db generic sync-status --job-id <ID>` は汎用文書の同期状況を表示する。引数は CLI のヘルプを確認し、通常検索と汎用検索の結果を混ぜない。フォールバックが発生した場合は明示する。
