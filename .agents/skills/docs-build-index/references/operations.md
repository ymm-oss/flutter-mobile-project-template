# 索引構築と管理

## 文書索引を構築する

通常は `build [--scope specs|rules|adr]` を実行する。対象 Markdown は変更しない。DLID の不足・重複で除外された文書は件数を示し、必要なら `check-dlid` で詳細を確認する。

利用者が整形・DLID 付与も同時に依頼した場合だけ、初回の `build` に `--prepare-documents` を付ける。索引構築より先に文書を更新するため、構築が確認待ち・失敗になっても更新は残る。構築と分ける場合は `embed-dlid` を使う。

`embed-dlid` と `build --prepare-documents` は、既定で `dl-` + 6文字を発行する。長形式（`DLID-` + 12文字）を発行するには `backend --dlid-format long` で共有設定を変更する。読み取りは両形式に対応する。

新規付与・再発行のセクション ID は見出し末尾に HTML コメントで書く。旧形式の平文も読み、再発行が不要な既存 ID はそのまま残す。DLID で見出しアンカーが変わる場合は、付与と同じ操作で、そのアンカーを指す相対 Markdown リンクを更新する。付与対象外の文書にある参照元も含む。更新できない場合は付与・索引構築を完了扱いにしない。通常の Markdown リンクは `check-links` の結果だけでは網羅できないため、実文書へ初めて導入するときは、付与前に有効だったリンクが更新後も解決することを確認する。

明示対象には `--key <独立キー> --paths <ファイル>...`、`--key <独立キー> --dirs <ディレクトリまたはパターン>... [--exclude <パターン>...]`、または `--all` が使える。`--paths-file` と JSON 形式の詳細は `build --help` を確認する。検索が返した対象指定で構築するときは `build --target-file <返されたパス>` を使用する。明示対象と `--scope` は併用しない。対象指定を自分で転記しない。

- `stage: embed-dlid` で原本の指定が必要なら、重複した文書・見出しの候補を示す。ユーザーが選んだ原本ごとに `--origin <DLID> <パス> <document|section> <行番号または ->` を渡し、対象を一つに絞って再実行する。選択を推測しない。
- `invoke_toc_updater`: `batches` ごとに `toc-updater` を起動し、`build_id` とそのバッチの文書 ID だけを渡す。Claude Code では同名の Agent、Codex では `.codex/agents/` の同名カスタムサブエージェントを使う。全員の完了を待って `--build-id <ID>` で再開する。既定範囲や `--scope` から始めた場合は、元の指定が複数でも現在処理中の単一 `--scope` だけを渡す。明示的な対象指定から始めた場合は、元の対象指定をそのまま渡す。再開時には `--prepare-documents`、`--origin`、`--docdb-startup` を渡さない。分割や順序は変えず、成否は CLI の結果で判定する。
- `pending_scopes` は最初の応答から保持しておく。現在の範囲が完了したら、未開始の範囲を順に単一 `--scope` で新規構築する（`--build-id` は付けない）。元の依頼に `--prepare-documents` があった場合は、後続の各範囲を開始するときにも引き継ぐ。構築を中止するときは、Agent が終了してから `abandon-build --build-id <ID>` を実行して予約を解除する。
- `confirm_docdb_startup` / `docdb_startup_failed` / `docdb_failed`: 返された原因・選択肢を示す。既存の doc-db の起動を案内し、ToC への切り替えはユーザーが選んだ場合のみ行う。`toc_published` が真なら「ToC は確定済み、DB 同期は失敗」と区別して返す。
- `done`: キーごとに基盤、版、変更件数、DLID 付与、参照検査、除外、DB 同期の結果を返す。別キーの失敗や確認待ちを成功扱いにしない。

Codex ではサブエージェントの同時起動枠を超えないようにバッチを順に処理してよい。完了したサブエージェントを閉じてから次を起動し、バッチ自体は変更しない。

参照の修正候補は `check-links`、変更影響は `check-impact` で確認できる。候補ごとに文書・行・修正内容を確認してから必要な箇所を直す。ハッシュだけを根拠に意味のある変更を検証済みと扱わない。

## DLID・バックエンド設定

- `embed-dlid [--scope …]`: 索引構築と分けて DLID を付与する。重複の場合は構築時と同じ手順で原本を指定する。
- `issue-dlid [--count N]`: 新規文書などに使う ID を、文書・設定・索引に書き込まず発行する。発行形式は共有設定に従い、作業ツリー内の既存 ID と同じ呼び出しで発行した ID との衝突を避ける。発行は予約ではないため、別の呼び出しやブランチでは書き込み後に重複を検査する。
- `backend`: 共有設定を表示する。`--backend auto|toc` や `--dlid-format short|long` で指定した項目だけを変更する。

## doc-db 操作

- `db generic add|remove|resync`: 汎用資料を登録・除外・再同期する。対象の文書は通常のプロジェクト索引とは別に管理する。
- `db trash|restore --key <KEY>` と `db delete-series`: 明示された管理操作だけを実行する。先に `db list` または `db trashed` で実際の KEY と series を確認する。ブランチ名を series 名とみなさない。CLI のヘルプで引数を確認し、対象の特定ができなければ実行しない。
