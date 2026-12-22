---
doc_link_id: dl-467q09
---

# CI<!-- dl-mqa1f3 -->

このドキュメントでは、GitHub Actions のワークフローの全体像と、PR と merge queue で実行する検査の違いを説明します。

## ワークフロー<!-- dl-1pm33a -->

| ワークフロー                 | 内容                                                      |
| ---------------------------- | --------------------------------------------------------- |
| [check-pr.yaml]              | PR の検査                                                 |
| [merge-queue.yaml]           | merge queue での検査                                      |
| [create-cache.yaml]          | 既定ブランチの mise、pub、build_runner のキャッシュの作成 |
| [auto-assign.yaml]           | レビュアーと担当者の設定                                  |
| [labels.yml]                 | リポジトリのラベルの同期（PR では dry-run）               |
| [pr-rebase-detector.yaml]    | rebase や force push の検知                               |
| [issue-dependabot.yml]       | 更新できるパッケージの Issue へのコメント                 |
| [issue-vulnerabilities.yaml] | 脆弱性の Issue 化                                         |
| [initialization.yaml]        | テンプレートから作ったリポジトリの初期化                  |

ファイル名が `wc-` で始まるワークフローは、上のワークフローから `workflow_call` で呼ぶ部品です。

## 実行するジョブを決める条件<!-- dl-nnsrwh -->

check-pr と merge-queue は、最初に [wc-changes.yml] で変更したファイルを調べ、関係するジョブだけを実行します。changes の後にほかのジョブを並列に実行し、最後に status-check を実行します。check-pr と merge-queue の check-secrets は changes を待たずに始まります。

| フィルタ          | 使うジョブ                            |
| ----------------- | ------------------------------------- |
| `actions`         | check-actions、check-actions-security |
| `src`             | analyze、check、test                  |
| `gen`             | diff-gen、check-dependencies          |
| `openapi`         | check-openapi                         |
| `openapi_diff`    | report-openapi-diff                   |
| `dprint`          | check-style-dprint                    |
| `spell`           | check-code-spell                      |
| `ai_skills`       | check-ai-skills                       |
| `vulnerabilities` | check-vulnerabilities                 |
| `doc_tools`       | test-doc-tools                        |

各フィルタの対象のファイルは [wc-changes.yml] を参照してください。ジョブの結果に関わるファイルは、そのジョブのフィルタに含めてください。含めないと、そのファイルだけを変えた PR ではジョブがスキップされ、検査されないまま通ります。

changes、check-secrets、status-check はフィルタを使わず、常に実行します。skip-comment は、どのフィルタにも当てはまらないときに実行します。

ブランチの保護ルールで必須にしているのは `status-check` だけです（[ブランチ運用ルールのステータスチェック](./BRANCH.md#ステータスチェック)）。`status-check` は、ほかのすべてのジョブが成功かスキップであることを確かめます。ジョブを追加したら、`status-check` の `needs` にも加えてください。加えないと、そのジョブが失敗してもマージできます。

check-pr.yaml と merge-queue.yaml は、同じジョブをそれぞれに定義しています。両方で実行するジョブを変えるときは、両方を変えてください。

## check-pr と merge queue の違い<!-- dl-enx2vr -->

merge queue は、最新の `main` に PR をマージした状態で検査します。PR の時点から変わりうる結果を確かめることが目的です。

### merge queue で実行しないジョブ<!-- dl-0mdezz -->

- skip-comment、check-dependencies、report-openapi-diff: PR にコメントするジョブで、merge queue には PR がないため実行しません。
- check-style-dprint、check-code-spell: check-pr でだけ検査します。

### check-secrets の範囲<!-- dl-hzmmgc -->

check-secrets は、check-pr と merge queue の両方で実行します。check-pr では PR の base から先端まで（`pull_request.base.sha..pull_request.head.sha`）、merge queue ではマージグループの base から先端まで（`merge_group.base_sha..merge_group.head_sha`）のコミットを検査します。マージグループの base は、キューの先頭のエントリでは `main` の先端、2 番目以降では直前のエントリのマージ結果です。

PR で検査したあとに `main` が進むと、検査する範囲と、設定と除外を読む base が変わります。そのため、merge queue でも検査し直します。どちらも、PR が足した `.gitleaks.toml` と `.gitleaksignore` は使いません（[コミットメッセージ規約の自動検証](./COMMIT_CONVENTION.md#自動検証)）。

### diff-gen の対象<!-- dl-p661mc -->

check-pr の diff-gen は、slang の生成を既定ブランチとの差分があるパッケージだけに絞ります（`melos run gen:diff:default`）。merge queue の diff-gen は、全パッケージで slang を生成します（`melos run gen`）。build_runner は、どちらも `build_runner build --workspace` で全パッケージを 1 回で生成し、`layers.yaml` からのレイヤー図生成もどちらも実行します。

melos の `diff` フィルタは、ファイルが変わったパッケージだけを選びます。たとえば、ルートの `pubspec.lock` だけが変わる slang の更新では、どのパッケージも選ばれず、古い生成コードのまま check-pr を通ります。merge queue で全パッケージを生成して、こうした漏れを止めます。

## melos bootstrap と yumemi_lints<!-- dl-3gy7pm -->

[Setup Application Runtime] は、すべてのジョブで `melos bootstrap` を実行します。bootstrap の post フックは使っていないため、増える時間はわずかです。時間のかかる処理を post フックに足さないでください。

`analysis_options.yaml` の `include:` は bootstrap では更新しません。diff-gen が bootstrap の後に `melos run update:yumemi_lints` と `(cd tools/layer_lint && dart run yumemi_lints update)` を実行し、差分が出たら失敗します。次の `analysis_options.yaml` を更新します。

- ルート: 自分の `analysis_options.yaml` を持たないパッケージは、この設定を使います。`include:` はルートの `pubspec.yaml` の `melos.command.bootstrap.environment` から決まります。
- yumemi_lints を `pubspec.yaml` の依存に直接書いたパッケージ（今は `samples/webview` とワークスペース外の `tools/layer_lint`）: `include:` はそのパッケージの `pubspec.yaml` の `environment` から決まります。

パッケージに自分の `analysis_options.yaml` を作るときは、そのパッケージの `pubspec.yaml` の `dev_dependencies` に yumemi_lints を書いてください。書かないと、そのパッケージの `include:` は検査されません。

`include:` は yumemi_lints のバージョンによっても変わります。`include:` を決める `pubspec.yaml` と `pubspec.lock`、書き直す `analysis_options.yaml` は、どれも diff-gen の `gen` フィルタ（`**.yaml`、`**/pubspec.lock`）に含まれます。

ルートでの実行は、yumemi_lints が公式に対応している使い方ではありません。yumemi_lints の簡易な YAML の読み取りは最後に出てくる `environment:` の `flutter` を読み、ルートの `pubspec.yaml` ではそれが `melos.command.bootstrap.environment` になります。また、`sdk: flutter` という行があると Flutter のプロジェクトと判定し、ルートでは melos の設定の `flutter_test` の下にこの行があります。ルートの `pubspec.yaml` の並びを変えて正しく読めなくなったときは、`update:yumemi_lints` が失敗するか、`include:` が書き換わって diff-gen が失敗します。

### ルートも melos のパッケージにする<!-- dl-tygy32 -->

`update:yumemi_lints` は、`packageFilters` の `dependsOn: yumemi_lints` で対象を選びます。ルートも選ばれるように、ルートの `pubspec.yaml` に `melos.useRootAsPackage: true` を書き、ルートも melos のパッケージとして扱います。ルートは `dev_dependencies` に yumemi_lints を書いているため、テンプレートから作ったプロジェクトで `samples/` を消しても、ルートの `include:` は検査されます。

`useRootAsPackage` はワークスペース全体の設定なので、ほかの melos のコマンドでもルートがパッケージに入ります。

- `melos clean` は、ルートの `.dart_tool` も消します。`mise run bootstrap` で元に戻ります。
- `packageFilters` のない `exec` のスクリプト（今は `upgrade` と `upgrade:major`）は、ルートでも実行されます。
- `melos list` と `melos bootstrap` が数えるパッケージに、ルート（`template_workspace`）が入ります。

`exec` のスクリプトを足すときは、ルートで実行されてもよいかを確かめてください。ルートで実行したくないときは、`packageFilters` でルートを外します（例: `dirExists: lib`。ルートには `lib/` がありません）。

## キャッシュ<!-- dl-534tb4 -->

mise と pub のキャッシュは [Setup Application Runtime]、build_runner のキャッシュは [wc-check-diff.yaml] と [create-cache.yaml] で扱います。`build_runner build --workspace` は、ルートの `.dart_tool/build` だけをキャッシュに使います。

GitHub Actions のキャッシュは、PR で保存したものはその PR からしか読めません。PR と merge queue の実行が共通して読めるのは、既定ブランチで保存したキャッシュです（[Restrictions for accessing a cache]）。そのため、mise と pub のキャッシュは [create-cache.yaml] から既定ブランチでだけ保存し、PR と merge queue はそれを復元します。保存するのは、Setup Application Runtime の `save-cache` が `true` で、既定ブランチで動いたときだけです。mise はジョブの終わりに保存し、最初の `flutter` で作られる Flutter tool もキャッシュに入れます。

build_runner のキャッシュも、create-cache.yaml の別のジョブで既定ブランチに保存します。キーは wc-check-diff.yaml と同じで、`mise.toml`、各パッケージの `pubspec.yaml`、`pubspec.lock` のハッシュです。Flutter のバージョンやワークスペースのパッケージが変わると、`pubspec.lock` が同じでも build_runner はキャッシュを捨てて最初から生成するため、これらもキーに入れています。キーと `path` を変えるときは、両方のワークフローを変えてください。同じキーのキャッシュは上書きできないため、すでにあれば生成しません。既定ブランチのキャッシュは、キーのファイルが変わるまで最初に保存した中身のままです。PR と merge queue の diff-gen はそれを復元し、変わったファイルだけを生成し直します。PR の diff-gen は、このキャッシュにキーが完全に一致すると、PR 側ではキャッシュを保存しません。そのため、同じ PR の 2 回目以降も、既定ブランチで保存したときから変わったファイルを毎回生成し直します。

mise のキャッシュのキーは 30 日ごとに変わるため、create-cache.yaml は毎日の schedule でも動きます。mise、pub、build_runner のキャッシュのキーに使うファイルは、create-cache.yaml の `paths` に含めてください。含めないと、そのファイルが変わっても次の schedule まで既定ブランチのキャッシュが作り直されず、PR と merge queue がキャッシュに当たらなくなります。

## PR のコードを実行するジョブ<!-- dl-3nv54v -->

check-pr と merge-queue のジョブは、PR のコードを実行します。テストのコードだけでなく、PR の `mise.toml` も実行の対象です。mise-action の `mise install` や `mise audit` のような mise のコマンドは、`[env]` の `_.source` や `exec()`、`[hooks]` に書いたコマンドを実行します。CI では `CI=true` が設定されているので、mise は `mise trust` なしで設定を信頼します。

今の設定でこれが問題にならないのは、次の条件がそろっているためです。

- `pull_request` と `merge_group` のイベントで動き、`pull_request_target` を使っていない
- トークンの権限は読み取りだけで、フォークからの PR にはシークレットが渡らない
- GitHub が用意するランナーで動き、ランナーはジョブごとに作り直される

次のように変えると、PR を出した人が CI の中でシークレットや書き込みの権限を使えるようになります。変える前に、PR のコードをその環境で実行してよいかを確かめてください。

- `pull_request_target` のイベントで PR のコードを checkout し、mise-action やテストを実行する
- PR のコードを実行するジョブに、シークレットや書き込みの権限（`permissions` の `write`）を渡す
- self-hosted runner で実行する。PR のコードがランナーに残したものが、同じランナーで動くあとのジョブに影響する

check-vulnerabilities は、PR の `mise.toml` の `[env]` を後続のステップに持ち込みません。また、ルートの `mise.toml` と、あれば `openapi/mise.toml` を mise が読まないとき（`.miserc.toml` の `ignored_config_paths` など）と、この 2 つの `mise.toml` 以外の mise の設定ファイルを読むときは失敗します。2 つの `mise.toml` に同じツールがあるときも、ルートのバージョンを調べられないため失敗します。ただし、上のとおり PR の `mise.toml` はコードを実行できるので、検査を壊すつもりの PR までは防げません。レビューでは、`mise.toml` の `[env]`、`[hooks]`、`[tool_alias]`、`[settings]` の変更や、実行ファイルの追加を、コードの変更として確かめてください。

### mise audit が調べられないツール<!-- dl-5ehbnn -->

check-vulnerabilities は、ルートの `mise.toml` と、あれば `openapi/mise.toml` のツールの脆弱性を `mise audit` で調べます。`mise audit` が調べられないツール（`unchecked`）があれば失敗します。ただし、ベースブランチでも調べられないツール（今は flutter と java）は除きます。backend を変えるだけで検査から外せないようにするためです。

`mise audit --help` によると、`mise audit` が調べられるのは次のツールです。

- npm、pipx、cargo、gem、go、dotnet、github、aqua、packslip の backend で入れたツール
- core のツールのうち、go、node、python、deno、bun、erlang

この検査で失敗したときは、上の backend でツールを入れられないかを確かめてください。たとえば `ubi:` の代わりに `github:` か `aqua:` を使います。調べられる backend がないツール（core の ruby や java など）を足すときは、そのツールの脆弱性をどう追うかをレビューで決めてください。受け入れると決めたら、同じ PR で [wc-check-vulnerabilities.yaml] の「Report new vulnerabilities」の判定を変え、そのツールを除いてください。マージしたあとは、そのツールもベースブランチで調べられないツールになるため、判定を変えなくても除かれます。

[auto-assign.yaml]: ../.github/workflows/auto-assign.yaml
[check-pr.yaml]: ../.github/workflows/check-pr.yaml
[create-cache.yaml]: ../.github/workflows/create-cache.yaml
[initialization.yaml]: https://github.com/ymm-oss/flutter-mobile-project-template/blob/main/.github/workflows/initialization.yaml
[issue-dependabot.yml]: ../.github/workflows/issue-dependabot.yml
[issue-vulnerabilities.yaml]: ../.github/workflows/issue-vulnerabilities.yaml
[labels.yml]: ../.github/workflows/labels.yml
[merge-queue.yaml]: ../.github/workflows/merge-queue.yaml
[pr-rebase-detector.yaml]: ../.github/workflows/pr-rebase-detector.yaml
[Restrictions for accessing a cache]: https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching#restrictions-for-accessing-a-cache
[Setup Application Runtime]: ../.github/actions/setup-application-runtime/action.yaml
[wc-changes.yml]: ../.github/workflows/wc-changes.yml
[wc-check-diff.yaml]: ../.github/workflows/wc-check-diff.yaml
[wc-check-vulnerabilities.yaml]: ../.github/workflows/wc-check-vulnerabilities.yaml
