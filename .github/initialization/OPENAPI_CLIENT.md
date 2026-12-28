---
title: "[初期セットアップ（任意）] OpenAPI から API クライアントを生成する"
labels:
  - initialization
  - optional
---

## 概要

この Issue の対応は任意です。

このプロジェクトには、OpenAPI の仕様書から [OpenAPI Generator] で Dart Dio の API クライアントを生成する骨格が [openapi/sample] にあります。

```text
openapi/
  mise.toml                      # OpenAPI Generator、Java、oasdiff のバージョン
  mise.lock
  <api_name>/
    configs/dart-dio.yaml        # ジェネレーターのオプション
    scripts/generate-client.sh   # 生成スクリプト
    templates/                   # 既定のテンプレートを上書きするファイル
    openapi.yaml                 # 仕様書
```

生成スクリプトは、ディレクトリ名の `<api_name>` を API 名として、`packages/api/<api_name>` に `internal_api_<api_name>` パッケージを生成します。
API が複数ある場合は、API ごとにディレクトリを分けてください。

OpenAPI Generator と、その実行に必要な Java のバージョンは [openapi/mise.toml] で固定しています。
ルートの `mise.toml` に置くと、リポジトリ全体の `JAVA_HOME` が変わり、Android のビルドに使う JDK も変わるため、分けています。
`mise bs` ではインストールされません。

同じ仕様書の `example` を返すモックサーバー（[packages/mock_server]）も、`mise run mock <api_name>` で起動できます。使い方は [docs/MOCK_SERVER.md] を参照してください。

## Todo

- [ ] `openapi/sample` を `openapi/<api_name>` に改名する
  - `<api_name>` は Dart のパッケージ名に使うため、`snake_case` にする
- [ ] `openapi/<api_name>/openapi.yaml` をプロジェクトの仕様書に差し替える
- [ ] `openapi/<api_name>/configs/dart-dio.yaml` の `pubDescription` を書き換える
- [ ] クライアントを生成する

  ```shell
  mise -C openapi install
  openapi/<api_name>/scripts/generate-client.sh
  ```

- [ ] ルートの [pubspec.yaml] の `workspace` に `packages/api/<api_name>` を追加する
- [ ] [packages/infrastructure/pubspec.yaml] の `dependencies` に `internal_api_<api_name>` を追加する

  ```yaml
  internal_api_<api_name>:
    path: ../api/<api_name>
  ```

- [ ] 依存関係を解決し、`*.g.dart` と、アプリに組み込むモックサーバーが読む仕様書の定数を生成する

  ```shell
  mise bs
  mise run gen
  ```

- [ ] infrastructure で、生成したクライアントの Dio の `baseUrl` に `apiBaseUrl` を受け取って渡す。[apps/app/lib/composition_root] では、`buildConfigProvider` から読んだ `BuildConfig.apiBaseUrl` を infrastructure に渡す
- [ ] [apps/app/flavor] の `dev.json`、`stg.json`、`prd.json` の `apiBaseUrl` を、各環境の API の URL に書き換える
  - 仕様書の `servers` の URL にパス（`/v1` など）があるときは、そのパスも含める。[.vscode/launch.json] と [.idea/runConfigurations/mock_debug.xml] の `mock-debug` の `apiBaseUrl` にも、同じパスを付ける
- [ ] モックサーバーを起動し、仕様書の `example` が返ることを確かめる

  ```shell
  mise run mock <api_name>
  ```

  `example` がない operation には 501 を返すため、モックで確かめたい operation には `example` を書く

- [ ] アプリを実行構成 `mock-debug` で起動し、API のリクエストがモックサーバーのログに出ることを確かめる。Android では先に `adb reverse` を実行する（[docs/MOCK_SERVER.md] の「アプリからの接続」を参照）

- [ ] 生成した `packages/api/<api_name>` と、ルートの [pubspec.yaml]・`pubspec.lock` をコミットする
- [ ] 生成したパッケージを `infrastructure` 以外から使う場合は、`layers.yaml` の `allow` に `api` を足し、`mise run gen` で [docs/ARCHITECTURE.md] の図を作り直す

仕様書を更新したときは、生成スクリプト、`mise bs`、`mise run gen` を同じ順で実行してください。モックサーバーを起動しているときは、起動し直してください。
`openapi` か `packages/api`、ルートの依存や解析の設定を変えた PR では、CI が生成し直した結果とコミット済みのものが一致するかを確かめます。

`openapi` を変えた PR では、CI が [oasdiff] で仕様書をベースブランチの仕様書と比べ、変更の一覧を PR にコメントします。
公開済みのアプリが API とやりとりできなくなる変更は「壊れる」と示します。壊れる変更があっても、CI は失敗しません。
PR の仕様書を読めないときと、oasdiff がほかの理由で失敗したときは、比べるジョブが失敗します。ベースブランチの仕様書を読めないときは、比べられなかったことをコメントに出し、ジョブは成功します。
`.oasdiff.yaml` などの oasdiff の設定ファイルは読みません。`fail-on` などの設定で、ジョブの結果が変わらないようにするためです。
コメントは 1 つで、push のたびに書き換えます。
仕様書の変更を取り消してベースブランチと同じに戻すと、比べるジョブが動かず、前のコメントが残ります。コメントに載せた「比べたコミット」で、いつの結果かを確かめてください。
手元で比べるときは、`mise -C openapi install github:oasdiff/oasdiff` を実行し、ベースブランチと分かれたところの `openapi` をリポジトリと同じ形で展開してから、リポジトリのルートで `scripts/report-openapi-diff.sh <展開したディレクトリ> .` を実行します（例: `mkdir -p /tmp/base && git archive "$(git merge-base origin/main HEAD)" openapi | tar -x -C /tmp/base`）。

OpenAPI を使わない場合は、次を削除してください。

- [ ] `openapi` ディレクトリ
- [ ] [.github/workflows/wc-check-openapi.yaml]、[.github/workflows/wc-report-openapi-diff.yaml]、[scripts/report-openapi-diff.sh]
- [ ] [.github/workflows/check-pr.yaml]、[.github/workflows/merge-queue.yaml]、[.github/workflows/wc-changes.yml] の `openapi` の記述
- [ ] [.github/workflows/check-pr.yaml]、[.github/workflows/wc-changes.yml] の `openapi_diff` の記述
- [ ] [docs/CI.md] のフィルタの表の `openapi` と `openapi_diff`、merge queue で実行しないジョブの report-openapi-diff、「mise audit が調べられないツール」の節の java
- [ ] `packages/mock_server` ディレクトリと、ルートの [pubspec.yaml] の `workspace` の `packages/mock_server`
- [ ] アプリへの組み込み
  - [ ] `apps/app/lib/mock_server` と `apps/app/test/mock_server` ディレクトリ
  - [ ] [apps/app/pubspec.yaml] の `internal_mock_server` と `shelf`
  - [ ] [apps/app/lib/app_initializer.dart] と [apps/app/lib/configuration/build_config.dart] の `embedMockServer` と `apiBaseUrlOverride`
  - [ ] ルートの [pubspec.yaml] の `gen:embedded_mock_spec` と、`gen`、`gen:diff:default`、`gen:diff:head` の `steps` の `gen:embedded_mock_spec`
  - [ ] [scripts/check-debug-tree-shaking.sh] の `forbidden_libraries` のモックサーバーの行
  - [ ] [AGENTS.md] の `internal_mock_server`、`embedMockServer`、`openapi/<api_name>/openapi.yaml` の記述
- [ ] [mise.toml] の `mock` タスク
- [ ] [.vscode/launch.json] と [.idea/runConfigurations/mock_debug.xml] の `mock-debug`
- [ ] [dprint.jsonc]、[cspell.jsonc]、[.gitattributes] の `packages/api` の行
- [ ] [.gitignore] の `mock_profiles/local` の行
- [ ] [docs/ARCHITECTURE.md] のディレクトリ構造の `openapi`、`packages/api`、`packages/mock_server` と、モックサーバーの注記
- [ ] `layers.yaml` の `api`、`mock_server`、`app_mock_server`、`app_mock_server_internal` のレイヤーと、`infrastructure` の `allow` の `api`、`app_entrypoint` の `allow` の `app_mock_server`。削除したら `mise run gen` で [docs/ARCHITECTURE.md] の図を作り直す
- [ ] [docs/GET_STARTED.md] の「モックサーバーの起動」と、末尾の `[モックサーバー]` のリンク定義、[docs/MOCK_SERVER.md]

削除したあとに `mise bs` を実行し、更新された `pubspec.lock` もコミットしてください。

`BuildConfig.apiBaseUrl` と [apps/app/flavor] の `apiBaseUrl` は削除しません。OpenAPI を使わずに API を呼ぶときも、`apiBaseUrl` を各環境の API の URL に書き換えてください。

<!-- Links -->

[OpenAPI Generator]: https://openapi-generator.tech/docs/generators/dart-dio/
[oasdiff]: https://github.com/oasdiff/oasdiff
[openapi/sample]: ../tree/main/openapi/sample
[openapi/mise.toml]: ../blob/main/openapi/mise.toml
[pubspec.yaml]: ../blob/main/pubspec.yaml
[AGENTS.md]: ../blob/main/AGENTS.md
[apps/app/pubspec.yaml]: ../blob/main/apps/app/pubspec.yaml
[apps/app/lib/app_initializer.dart]: ../blob/main/apps/app/lib/app_initializer.dart
[apps/app/lib/configuration/build_config.dart]: ../blob/main/apps/app/lib/configuration/build_config.dart
[scripts/check-debug-tree-shaking.sh]: ../blob/main/scripts/check-debug-tree-shaking.sh
[packages/infrastructure/pubspec.yaml]: ../blob/main/packages/infrastructure/pubspec.yaml
[mise.toml]: ../blob/main/mise.toml
[dprint.jsonc]: ../blob/main/dprint.jsonc
[cspell.jsonc]: ../blob/main/cspell.jsonc
[.gitattributes]: ../blob/main/.gitattributes
[.gitignore]: ../blob/main/.gitignore
[.github/workflows/wc-check-openapi.yaml]: ../blob/main/.github/workflows/wc-check-openapi.yaml
[.github/workflows/wc-report-openapi-diff.yaml]: ../blob/main/.github/workflows/wc-report-openapi-diff.yaml
[scripts/report-openapi-diff.sh]: ../blob/main/scripts/report-openapi-diff.sh
[docs/CI.md]: ../blob/main/docs/CI.md
[.github/workflows/check-pr.yaml]: ../blob/main/.github/workflows/check-pr.yaml
[.github/workflows/merge-queue.yaml]: ../blob/main/.github/workflows/merge-queue.yaml
[.github/workflows/wc-changes.yml]: ../blob/main/.github/workflows/wc-changes.yml
[docs/ARCHITECTURE.md]: ../blob/main/docs/ARCHITECTURE.md
[docs/GET_STARTED.md]: ../blob/main/docs/GET_STARTED.md
[docs/MOCK_SERVER.md]: ../blob/main/docs/MOCK_SERVER.md
[packages/mock_server]: ../tree/main/packages/mock_server
[apps/app/lib/composition_root]: ../tree/main/apps/app/lib/composition_root
[apps/app/flavor]: ../tree/main/apps/app/flavor
[.vscode/launch.json]: ../blob/main/.vscode/launch.json
[.idea/runConfigurations/mock_debug.xml]: ../blob/main/.idea/runConfigurations/mock_debug.xml
