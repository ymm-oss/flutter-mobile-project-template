# セキュリティ検査

このドキュメントでは、CI で行うセキュリティ検査と、他人の PR のコードを手元で実行する前の確認手順をまとめます。

## CI の検査

| ジョブ                   | ワークフロー                        | 見ているもの                                                                                                                                                        |
| ------------------------ | ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `check-vulnerabilities`  | [check-pr.yaml]、[merge-queue.yaml] | [OSV-Scanner] で `pubspec.lock` と `bun.lock` の依存を、[mise audit] で `mise.toml` のツールを調べます。PR のベースになかった脆弱性が見つかると失敗します。         |
| `check-secrets`          | [check-pr.yaml]、[merge-queue.yaml] | [gitleaks] で、ベースから先端までのコミットにトークンや鍵などの秘密情報が含まれていないかを調べます。                                                               |
| `check-actions-security` | [check-pr.yaml]、[merge-queue.yaml] | [zizmor] で、`.github` 以下のワークフローに権限の与えすぎなどの危険な記述がないかを調べます。                                                                       |
| `vulnerabilities`        | [issue-vulnerabilities.yaml]        | 毎週月曜日の朝 9:00（日本時間）に、既定ブランチの `pubspec.lock` と `bun.lock` を OSV-Scanner で、`mise.toml` のツールを mise audit で調べ、結果を Issue にします。 |

検査の前提は次のとおりです。

- `check-vulnerabilities` と `check-actions-security` は、対象のファイルに変更があるときだけ動き、それ以外はスキップします。対象ファイルは [wc-changes.yml] を参照してください。
- `check-vulnerabilities` は、すでにある脆弱性では失敗しません。既存の脆弱性は [issue-vulnerabilities.yaml] が作る `vulnerability` ラベルの Issue で追います。
- どの検査も、PR のコードに悪意があるかどうかまでは判定できません。PR に含まれる `mise.toml` も、mise が読み込むとコードとして実行されます。レビュー時に確認すべき点は、[CI の「PR のコードを実行するジョブ」](./CI.md#pr-のコードを実行するジョブ)を参照してください。

## 他人の PR を手元で実行する前の手順

他人の PR とは、作成者（`author`）が `gh` のログインユーザー（`gh api user --jq .login`）以外の PR で、Dependabot などの bot の PR も含みます。依存の取得（`mise bs` など）、コード生成、解析、フォーマット、テスト、ビルドなどでは、他人の PR の依存、スクリプト、`mise.toml` が手元で実行され、悪意のある処理も動いてしまいます。そのため、AI は次の手順に従います。

1. ユーザーから依頼されたときだけ実行します。`pr-review` スキルでのレビュー依頼も、実行の依頼に含めます。
2. `gh pr checks <PR 番号>` で `changes`、`check-vulnerabilities`、`check-secrets`、`check-actions-security` を確かめます。実行されたジョブは `changes / changes` や `check-secrets / check-secrets` のように表示されることがあります。`check-vulnerabilities` と `check-actions-security` は、対象ファイルに変更がないときだけでなく、`changes` が失敗したときも `skipping` になります。そのため、`changes` が `pass` で、残りの 3 つが `pass` か `skipping` のときだけ次へ進みます。4 つのうち 1 つでも `fail` や `pending` があるか、どれかが一覧にないとき（CI が動いていない場合も含む）は実行せず、通っていない検査や一覧にない検査をユーザーに伝えます。
3. 次のファイルを書き換えると、手順 2 の検査結果を変えたり、手元で任意のコマンドを実行したりできます。そのため、これらに変更がある PR では、変わったファイルを示して、実行してよいかユーザーに確かめます。断られたら実行しません。CI の設定以外は、どの階層にあっても対象です。
   - CI の設定（ルートにあるものだけ）: `.github/` 以下のすべてのファイル、`osv-scanner.toml`、`zizmor.yml`、`zizmor.yaml`
   - 依存とツール: `pubspec.yaml`、`pubspec.lock`、`package.json`、`bun.lock`、`mise.toml`、`mise.lock`
   - スクリプトとフック: `tools/`、`scripts/`、`hook/`、`.husky/` の下のファイル、シェルスクリプト、`build.yaml`
   - ビルドの設定: `android/` と `ios/` の下のファイル（`apps/app/android/` など）
4. 手順 2 の条件を満たし、手順 3 のファイルに変更がなければ、ユーザーに確認せず実行してよいです。

手順 3 の「CI の設定」の範囲は、次の理由で決めています。

- CI の検査は PR に含まれるワークフローと設定で動くため、`.github/` 以下は、どのファイルが検査結果に影響するかを見分けず、すべて対象にします。
- CI が読む設定はルートと `.github/` にあるものだけなので、ほかの階層の `osv-scanner.toml`、`zizmor.yml`、`zizmor.yaml` は対象にしません。
- gitleaks の設定は PR のベースから読まれ、PR で書き換えても `check-secrets` に効かないので、対象にしません。

[check-pr.yaml]: ../.github/workflows/check-pr.yaml
[issue-vulnerabilities.yaml]: ../.github/workflows/issue-vulnerabilities.yaml
[merge-queue.yaml]: ../.github/workflows/merge-queue.yaml
[wc-changes.yml]: ../.github/workflows/wc-changes.yml
[OSV-Scanner]: https://google.github.io/osv-scanner/
[gitleaks]: https://github.com/gitleaks/gitleaks
[mise audit]: https://mise.jdx.dev/cli/audit.html
[zizmor]: https://docs.zizmor.sh/
