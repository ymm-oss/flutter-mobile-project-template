---
doc_link_id: dl-jc9nes
---

# Model Context Protocol (MCP) Server <!-- dl-05ejv3 -->

## 概要 <!-- dl-x4dwyg -->

Model Context Protocol (MCP) は、AIアシスタントがローカル環境やクラウドサービスと安全に対話するためのプロトコルです。以下のような特徴があります：

- AIアシスタントが外部ツールやサービスを利用可能
- 標準化されたインターフェースによる安全な操作
- 拡張可能なツールセットの提供

MCPサーバーは、特定のドメインやサービス（Flutterアプリの操作、Dartの解析等）に対して、AIアシスタントが実行可能な操作を提供します。各サーバーは独自の機能セットを持ち、それらを安全に実行するための仕組みを提供します。

本ドキュメントでは、

- [Marionette MCP Server](#marionette-mcp-server)
- [Dart and Flutter MCP Server](#dart-and-flutter-mcp-server)

の設定方法を記載する。

## 前提条件 <!-- dl-twkp3c -->

> [!Note]
> Claude Code で使用されることを想定しています。

1. `mise bs` を実行する。先に MCP Server を起動すると `.dart_tool/package_config.json` が作られるため、`mise run check` などで bootstrap が飛ばされ、husky のフックなど一部の依存が入らないままになる
2. プロジェクトの要件に応じ、有効化する MCP Server を選定し、以後の作業を実施する
3. [.mcp.sample.json] をリポジトリのルートに `.mcp.json` としてコピーし、使わない MCP Server を消す。`.mcp.json` は gitignore しているため、各自の設定はコミットされない
4. 後述する各種 MCP Server のセットアップを実施する
5. Claude Code を起動し直す。`.mcp.json` の MCP Server を使ってよいか確認されたら承認する。接続の状態は `/mcp` で確かめられる

Cursor を使う場合は、`.mcp.json` と同じ内容を `.cursor/mcp.json` に書いてください。

Codex 用の設定例は、このドキュメントでは扱いません。

## 利用上の注意点 <!-- dl-jhbfzh -->

### プライバシーとセキュリティ <!-- dl-y8s3q7 -->

- AIアシスタントとのやり取りでも機密情報の共有は避けてください

### コミュニケーションのベストプラクティス <!-- dl-h9ebhs -->

- 明確で具体的な指示を出すことで、意図した操作が行われやすくなります
- 複雑な操作は、段階的に指示することをおすすめします

## Marionette MCP Server <!-- dl-rgt9f8 -->

### Marionette MCP Server 概要 <!-- dl-hkafkq -->

[Marionette MCP]は、DebugまたはProfileモードで実行中のFlutterアプリにVM Service経由で接続し、AIアシスタントから次の操作を可能にします。

- 画面上の対話可能なWidgetと状態の取得
- テキストやWidget種別を使ったタップ、スクロール、文字入力
- スクリーンショット、ログ、操作レポートの取得
- Hot reload、Hot restart（Debugモードのアプリのみ）

Releaseビルドや自動回帰テストの代替には使用しません。再現性が必要なシナリオはWidget testまたはIntegration testとして実装してください。

### セットアップ <!-- dl-rwstwk -->

[前提条件](#前提条件)のとおり `.mcp.json` を用意し、`marionette` を残してください。

MCP Server の `marionette_mcp` は、ルートの `pubspec.yaml` の `dev_dependencies` にあります。`mise run bootstrap` で入るため、追加のインストールは不要です。`.mcp.json` の `dart run marionette_mcp` は、リポジトリの外で実行すると `marionette_mcp` を見つけられません。

`marionette_mcp` と `marionette_flutter`（`apps/app` と `apps/catalog`）は、パッチまで同じバージョンにしてください。`connect` のときにバージョンが完全に一致するかを確かめ、違うと接続できません。片方のバージョンを変えるときは、ルートの `pubspec.yaml` とアプリの `pubspec.yaml` の両方を変え、`pubspec.lock` でも 2 つが同じバージョンになっていることを確かめてください。

### アプリの起動 <!-- dl-zqpwyx -->

VS CodeまたはIntelliJ IDEAでは、次のRun Configurationを使用できます。

- `dev-debug-marionette`
- `ui-catalog-marionette`

CLIから起動する場合は次のコマンドを使用します。

```shell
# 本体アプリ
cd apps/app
mise exec -- flutter run \
  --target lib/main_marionette.dart \
  --dart-define-from-file=flavor/dev.json

# UI Catalog（例: macOS）
cd ../catalog
mise exec -- flutter run \
  --target lib/main_marionette.dart \
  --device-id macos
```

起動ログに表示されるVM Service URIを、AIアシスタントからMarionetteの`connect`へ渡します。接続後は`get_interactive_elements`で要素を取得してから操作してください。

### Bindingの制約 <!-- dl-f6vytj -->

- `MarionetteBinding`はFlutterプロセスで最初に初期化する必要があります。
- 通常起動は`main.dart`、Marionetteを使用する場合だけ`main_marionette.dart`を選択してください。
- `flutter test`ではTest Bindingを使用するため、`main_marionette.dart`を呼び出さないでください。
- Marionette用entrypointはDebug/Profile確認専用です。Release buildには通常の`main.dart`を使用してください。
- セッションレポートは`.marionette/sessions/`へ出力されます。

## Dart and Flutter MCP Server <!-- dl-h19rgb -->

### Dart and Flutter MCP Server 概要 <!-- dl-nh7hm0 -->

[Dart and Flutter MCP Server]は、Dart SDK に含まれる MCP Server です。mise で管理している Dart SDK の `dart mcp-server` で起動するため、追加のインストールは不要です。AI アシスタントから次の操作ができます。

- 実行中のアプリのランタイムエラーと Widget ツリーの取得
- Hot reload、Hot restart
- 静的解析、シンボルの検索
- pub.dev の検索、依存パッケージのソースの参照
- アプリの起動と停止（既定では無効）

依存パッケージのソースを検索する `rip_grep_packages` は ripgrep（`rg`）を使います。ripgrep がない環境では、`read_package_uris` でソースを読んでください。

一部の公式スキルは、この Server のツールを前提にしています。対象のスキルは [AI スキルの配置] を見てください。

### Dart and Flutter MCP Server 有効化 <!-- dl-yctn52 -->

[前提条件](#前提条件)のとおり `.mcp.json` を用意し、`dart` を残してください。追加のインストールは不要です。

[.mcp.sample.json] では、既定で有効なツールから `pub` を外して使います。依存の変更は [AGENTS.md] のとおりルートの `pubspec.yaml` と `mise run bootstrap` で行うため、`dart pub add` などを実行する `pub` は `--disable pub` で無効にしています。pub.dev を検索する `pub_dev_search` は使えます。アプリは `flutter run` か IDE で起動し、AI アシスタントは DTD を経由して接続します（[実行中のアプリへの接続](#実行中のアプリへの接続)）。

`launch_app` を使うスキル（`flutter-add-integration-test` など）を使うときは、`.mcp.json` の `dart` の `args` の末尾に `--enable` と `flutter_app_lifecycle` を足してください。`launch_app`、`stop_app`、`list_devices`、`get_app_logs`、`list_running_apps` が有効になります。

```json
"args": ["exec", "--", "dart", "mcp-server", "--disable", "pub", "--enable", "flutter_app_lifecycle"]
```

`dart_fix`、`dart_format`、`run_tests`、`create_project` も既定では無効です。フォーマットとテストは [AGENTS.md] のとおり `mise run` のタスクで実行するため、有効にしません。`analyze_files` は既定で有効ですが、作業を終える前の検査は `mise run check` で行ってください。

### 実行中のアプリへの接続 <!-- dl-k1s1wh -->

ランタイムエラーや Widget ツリーの取得など、実行中のアプリを扱うツールは、Dart Tooling Daemon（DTD）への接続が必要です。AI アシスタントが `dtd` ツールで DTD を探し、接続します。

`flutter run` や IDE で起動したアプリに接続できます。`flutter run` に追加の引数は不要です。`launch_app` を有効にした場合は、`launch_app` で起動したアプリにも接続できます。

### Flutter Driver の制約 <!-- dl-kwbb82 -->

`flutter_driver_command`（`tap`、`enter_text` など）を使うには、アプリで `enableFlutterDriverExtension()` を呼び出す必要があります。呼び出していないアプリでは、このツールはエラーになります。

- `enableFlutterDriverExtension()` は Flutter Driver 用の Binding を初期化します。Flutter のアプリが持てる Binding は 1 つだけのため、`MarionetteBinding` を使う `main_marionette.dart` とは同時に使えません。
- テンプレートには Flutter Driver 用の entrypoint がありません。使う場合は、`flutter_driver` を `dev_dependencies` に追加し、別の entrypoint を用意してください。`lib/` の下の entrypoint から `dev_dependencies` のパッケージを import すると `depend_on_referenced_packages` のエラーになるため、`main_marionette.dart` と同じく `// ignore_for_file: depend_on_referenced_packages` を付け、その直前の行に理由のコメントを書きます。理由のコメントがないと、`document_ignores` で解析が失敗します。

### Marionette MCP との使い分け <!-- dl-vs5dgq -->

| 目的                                                 | 使う Server                 |
| ---------------------------------------------------- | --------------------------- |
| 画面をタップ、スクロール、文字入力して動作を確かめる | Marionette MCP              |
| ランタイムエラーや Widget ツリーを調べる             | Dart and Flutter MCP Server |
| 静的解析、シンボルの検索、依存パッケージを調べる     | Dart and Flutter MCP Server |

- Marionette MCP は、Flutter Driver の拡張を入れなくても、テキストや Widget の種類で要素を指定して操作できます。
- Marionette MCP は、ランタイムエラーの取得、Widget ツリーの検査、静的解析の代わりになりません。
- Marionette MCP は VM Service 経由で接続するため、対象は Debug または Profile モードのアプリに限られます。
- Dart and Flutter MCP Server でランタイムエラーや Widget ツリーの取得、Hot reload、Hot restart が使えるのは Debug モードのアプリだけです。Profile モードのアプリでは、Flutter のエラーや Widget ツリーは取得できず、Hot reload と Hot restart も実行できません。
- どちらの Server も、OS のネイティブ UI（許可ダイアログなど）は操作できません。

## 参考 <!-- dl-6j065f -->

- [Marionette MCP]
- [Dart and Flutter MCP Server]

<!-- URLs -->

[.mcp.sample.json]: ../.mcp.sample.json
[Marionette MCP]: https://marionette.leancode.co/docs/
[Dart and Flutter MCP Server]: https://github.com/dart-lang/ai/tree/main/pkgs/dart_mcp_server
[AI スキルの配置]: AI_SKILLS.md#dart-and-flutter-mcp-server-を前提にするスキル
[AGENTS.md]: ../AGENTS.md
