# AGENTS.md

このプロジェクトは、Flutter モバイルアプリケーション開発を迅速に開始し、一定の品質基準を保つための標準テンプレートである。
ユーザーの目的は「テンプレートの改善・進化」であり、「テンプレートを使ってプロジェクトを作る」ではない。

## 環境

- Flutter SDK は mise で管理している。
- clone や worktree を新しく作ったら `mise bs` を実行する。実行しないと依存が入らず、コミット時のフック（husky）も動かない。
- 複数のパッケージを Melos でまとめて管理している。
  - 共通の依存（ルートの `pubspec.yaml` の `melos.command.bootstrap`）のバージョンは、ルートだけで変える。
  - 共通の依存をパッケージに足すときは、そのパッケージの `pubspec.yaml` にもルートと同じバージョンで書く。ルートに書いただけでは、パッケージに入らない。
  - `pubspec.yaml` を変えたら `mise run bootstrap` を実行する。

## コマンド

- コマンドは原則 `mise run <タスク>` で実行する。中身は `mise.toml` の `[tasks]` にある。タスクに無い操作だけ、`mise exec -- <コマンド>` で実行する。
- 作業中は、変えたところだけを確かめる。パスはリポジトリのルートから書く。空白で区切って、複数渡せる。
  - 解析: `mise run analyze <ファイルやディレクトリ>...`
  - テスト: `mise run test <テストファイルやパッケージのディレクトリ>...`
- 作業を終える前に `mise run check` を実行する。失敗したら直し、通るまで繰り返す。
  - フォーマットを実行してから、解析（info も含む）、循環参照、テストを検査する。フォーマットはファイルを書き換える。
  - どれかが失敗しても、残りの検査を最後まで実行する。失敗はまとめて直す。
  - 生成されたファイルが最新かは検査しない。作り直すのを忘れても `check` は通る。
  - 失敗した検査だけをやり直すときは、解析は `mise run analyze`、テストは `mise run test` を使う。フォーマットと循環参照は `check` をやり直す。
- `MISE_TASK_OUTPUT=summary` が渡っているとき（Claude Code と Codex はリポジトリの設定で渡している）、成功したタスクの出力は `[test] passed` のような 1 行になり、失敗したタスクの出力は表示される。出力が 64 KiB を超えると末尾しか表示されないので、`output truncated` と出たら `mise tasks log <タスク>` で全体を読む。
  - 成功したタスクの出力はログに残っている。実行し直さずに、`mise tasks log <タスク>` で読む。`<タスク>` には `check` ではなく、`[format] passed` のような行の `[ ]` の中の名前を渡す。
  - テストは失敗したものしか出力しないので、成功したテストはログにも残らない。成功したテストも見るときは、`MISE_TASK_OUTPUT=interleave mise run <タスク>` で実行し直す。
- `debug`、`internal_mock_server`、`embedMockServer` への参照を変えたときは、`mise run check:debug_tree_shaking` も通ることを確かめる。リリースビルドを作るため時間がかかり、`check` には含めていない。
- `layers.yaml`、`tools/layer_lint`、または Flutter / Dart SDK を変えたときは、`mise run check:layer_lint` も通ることを確かめる。一時ファイルを作成してプラグインの実動作とレイヤー図の一致を検証するため、`check` には含めていない。

## 生成されたファイル

- `*.g.dart`、`*.freezed.dart` などの生成されたファイルは直接直さない。元のファイルを直す。
- 次のどれかを変えたら、`mise run gen` で作り直す。
  - `part` で `*.g.dart` や `*.freezed.dart` などを取り込んでいる Dart のファイル
  - `apps/catalog` の `@UseCase`（追加、削除、名前の変更）
  - i18n の定義（`*.i18n.json`）
  - `pubspec.yaml` の `flutter.assets` に載っている画像などのファイル（追加、削除、名前の変更）
  - `layers.yaml`（`docs/ARCHITECTURE.md` のレイヤー図を再生成する）
  - `openapi/<api_name>/openapi.yaml`（アプリに組み込むモックサーバーが読む）

## レイヤーと置き場所

- ドメインのロジックは `domain_logic` に、データ取得や外部連携は `infrastructure` に置く。`presentation` に直接書かない。依存性の注入は `apps/app/lib/composition_root` で行う。
- `internal_mock_server` は `apps/app/lib/mock_server/embedded_mock_server.dart` から、生成した仕様書の定数（`embedded_mock_spec.g.dart`）は `apps/app/lib/mock_server/` からだけ参照する。組み込みを有効にしないビルドから外すため。定数は `check:debug_tree_shaking` で検出できない。
- レイヤー間の依存方向は [`layers.yaml`](layers.yaml) で定義し、`tools/layer_lint` で `dart analyze` と CI のときに検査している。
- `layer_import` のエラーは、コードの依存の向きを直して解消する。エラーを消すためだけに `layers.yaml` を変えたり、コードを別のレイヤーへ移したりしない。
- 依存の向きを変える必要があるときは、`layers.yaml` の変更案を人に示し、合意してから変える。パッケージを足すときの `allow` も同じ。人が決めたアーキテクチャの変更に合わせて書き換えるのはよい。
- パッケージを足したら、`layers.yaml` の `layers` に登録する。[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) の図は `layers.yaml` から生成するので、直接直さない。

## 公式スキルとの関係

- 公式の Dart / Flutter スキルとこのリポジトリの決まりが違うときは、このリポジトリの決まりを優先する。
- 公式スキルは原則として書き換えない。

## コミットとブランチ

- コミットメッセージは Conventional Commits に従う（`<type>(<scope>): <description>`）。
  - コミット時の自動チェック（husky）を含めた詳細は [docs/COMMIT_CONVENTION.md](docs/COMMIT_CONVENTION.md) を見る。
- ブランチ名は `<種別>/GH-<Issue 番号>/<目的>` を推奨する（例: `feat/GH-123/add-new-feature`）。
  - あくまで推奨であり、柔軟に決めてよい。詳しくは [docs/BRANCH.md](docs/BRANCH.md) を見る。

## AI と人の分担

- 仕様やアーキテクチャの判断、規約やドキュメントの方針は、人と一緒に決める。それ以外の実装や検査の修正は AI に任せてよい。
- 確認したいことは 1 問ずつ聞く。選択肢とおすすめを添える。
- 重要な判断では、反対案と失敗するケースを出す。

## 改善

- AI が同じ間違いを 2 回以上したら、`AGENTS.md`、各ツールの hooks（Claude Code、Cursor、Codex）、スキルのどれかを改善するよう提案する。
