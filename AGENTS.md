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

## 生成されたファイル

- `*.g.dart`、`*.freezed.dart` などの生成されたファイルは直接直さない。元のファイルを直す。
- 次のどれかを変えたら、`mise run gen` で作り直す。
  - `part` で `*.g.dart` や `*.freezed.dart` などを取り込んでいる Dart のファイル
  - `apps/catalog` の `@UseCase`（追加、削除、名前の変更）
  - i18n の定義（`*.i18n.json`）
  - `pubspec.yaml` の `flutter.assets` に載っている画像などのファイル（追加、削除、名前の変更）
  - `openapi/<api_name>/openapi.yaml`（アプリに組み込むモックサーバーが読む）

## レイヤーと置き場所

- ドメインのロジックは `domain_logic` に、データ取得や外部連携は `infrastructure` に置く。`presentation` に直接書かない。
- `presentation` から `application` や `infrastructure` を直接 import しない。依存性の注入は `apps/app/lib/composition_root` で行う。
- `debug` は `apps/app/lib/debug/debug_features_impl.dart` からだけ参照する。リリースビルドから外すため。
- `internal_mock_server` は `apps/app/lib/mock_server/embedded_mock_server.dart` から、生成した仕様書の定数（`embedded_mock_spec.g.dart`）は `apps/app/lib/mock_server/` からだけ参照する。組み込みを有効にしないビルドから外すため。定数は `check:debug_tree_shaking` で検出できない。
- パッケージの依存や import を足す前に、[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) の図で依存方向を確かめる。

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

## 前提を確かめる

Issue や依頼、今の実装は、書いた人がその時点で知っていたことをもとに作られている。そのまま前提にすると、目的により合う道を見落とし、誤った主張がそのまま残る。

- Issue や依頼に書かれた具体的な手段（設定値や構成など）は案として扱い、着手前に目的を確かめて、対象（ジョブやファイルなど）ごとに別の選択肢と比べる。要件と変更範囲を変えずに、より目的に合う手段があれば、先に実装して違いと理由を報告し、PR などで人と確認する。要件や変更範囲を変えることになるなら、実装の前に人と決める。比べた別の手段と選んだ理由が依頼に書かれているときだけ、その手段に従う。
- Issue、PR、レビューに書かれた事実の主張（動作、原因、外部の仕様や経緯）は「確認済み」とあっても仮説として扱う。動作の主張は条件を変えて実行し、主張どおりの差が出たときだけ採用する。外部の仕様や経緯は一次情報の該当箇所で確かめる。確かめられないことはコードやドキュメント、コメントなどに事実として書かず、未確認として人に伝える。

## 改善

- AI が同じ間違いを 2 回以上したら、`AGENTS.md`、各ツールの hooks（Claude Code、Cursor、Codex）、スキルのどれかを改善するよう提案する。
