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
- [ ] 依存関係を解決し、`*.g.dart` を生成する

  ```shell
  mise bs
  dart run melos run gen:build
  ```

- [ ] 生成した `packages/api/<api_name>` と、ルートの [pubspec.yaml]・`pubspec.lock` をコミットする
- [ ] 生成したパッケージを `infrastructure` 以外から使う場合は、[docs/ARCHITECTURE.md] の依存の向きを書き換える

仕様書を更新したときは、生成スクリプト、`mise bs`、`dart run melos run gen:build` を同じ順で実行してください。
`openapi` か `packages/api`、ルートの依存や解析の設定を変えた PR では、CI が生成し直した結果とコミット済みのものが一致するかを確かめます。

`openapi` を変えた PR では、CI が [oasdiff] で仕様書をベースブランチの仕様書と比べ、変更の一覧を PR にコメントします。
公開済みのアプリが API とやりとりできなくなる変更は「壊れる」と示します。壊れる変更があっても、CI は失敗しません。
PR の仕様書を読めないときは、比べるジョブが失敗します。ベースブランチの仕様書を読めないときは、比べられなかったことをコメントに出し、ジョブは成功します。
コメントは 1 つで、push のたびに書き換えます。
仕様書の変更を取り消してベースブランチと同じに戻すと、比べるジョブが動かず、前のコメントが残ります。コメントに載せた「比べたコミット」で、いつの結果かを確かめてください。
手元で比べるときは、`mise -C openapi install` を実行してから、`scripts/report-openapi-diff.sh <比べる元のディレクトリ> .` を実行します。

OpenAPI を使わない場合は、次を削除してください。

- [ ] `openapi` ディレクトリ
- [ ] [.github/workflows/wc-check-openapi.yaml]、[.github/workflows/wc-report-openapi-diff.yaml]、[scripts/report-openapi-diff.sh]
- [ ] [.github/workflows/check-pr.yaml]、[.github/workflows/merge-queue.yaml]、[.github/workflows/wc-changes.yml] の `openapi` の記述
- [ ] [.github/workflows/check-pr.yaml]、[.github/workflows/wc-changes.yml] の `openapi_diff` の記述
- [ ] [docs/CI.md] のフィルタの表の `openapi` と `openapi_diff`、merge queue で実行しないジョブの report-openapi-diff
- [ ] [dprint.jsonc]、[cspell.jsonc]、[.gitattributes] の `packages/api` の行
- [ ] [docs/ARCHITECTURE.md] のディレクトリ構造の `openapi` と `packages/api`、依存の図の `api`

<!-- Links -->

[OpenAPI Generator]: https://openapi-generator.tech/docs/generators/dart-dio/
[oasdiff]: https://github.com/oasdiff/oasdiff
[openapi/sample]: ../tree/main/openapi/sample
[openapi/mise.toml]: ../blob/main/openapi/mise.toml
[pubspec.yaml]: ../blob/main/pubspec.yaml
[dprint.jsonc]: ../blob/main/dprint.jsonc
[cspell.jsonc]: ../blob/main/cspell.jsonc
[.gitattributes]: ../blob/main/.gitattributes
[.github/workflows/wc-check-openapi.yaml]: ../blob/main/.github/workflows/wc-check-openapi.yaml
[.github/workflows/wc-report-openapi-diff.yaml]: ../blob/main/.github/workflows/wc-report-openapi-diff.yaml
[scripts/report-openapi-diff.sh]: ../blob/main/scripts/report-openapi-diff.sh
[docs/CI.md]: ../blob/main/docs/CI.md
[.github/workflows/check-pr.yaml]: ../blob/main/.github/workflows/check-pr.yaml
[.github/workflows/merge-queue.yaml]: ../blob/main/.github/workflows/merge-queue.yaml
[.github/workflows/wc-changes.yml]: ../blob/main/.github/workflows/wc-changes.yml
[docs/ARCHITECTURE.md]: ../blob/main/docs/ARCHITECTURE.md
