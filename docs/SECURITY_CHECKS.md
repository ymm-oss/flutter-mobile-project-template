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

`mise bs` やテスト、ビルドを動かすと、PR に含まれる依存やスクリプトがそのまま実行されます。そのため、AI は次の手順を守ります。

1. 他人の PR のコードを手元で実行すると、悪意のある処理もそのまま動いてしまうため、ユーザーから依頼されたときだけ実行します。`pr-review` スキルでレビューを頼まれたときも、実行の依頼に含めます。
2. 検査に通っていない PR を誤って実行しないように、実行する前に `gh pr checks <PR 番号>` で `check-vulnerabilities`、`check-secrets`、`check-actions-security` の状態を確かめます。3 つとも `pass` か `skipping` であれば、手順 4 に進みます。なお、`skipping` は対象ファイルに変更がないことを示します。
3. `fail` や `pending` がある、CI が動いていないなど、それ以外の状態では安全を確かめられないため、実行せずに、通っていない検査をユーザーに伝えます。
4. CI の設定、依存、スクリプトが変わる PR は、検査に通っていても安全とは言い切れないため、変わったファイルを示したうえで、実行してよいかをユーザーに確かめます。対象のファイルは、[pr-review スキルの「手元で実行する前に」](../.agents/skills/pr-review/SKILL.md#1-対象を取得する)を見てください。

CI の設定が変わる PR でユーザーに確かめるのは、その PR では 3 つの検査の結果を信用できないためです。check-pr は `pull_request` イベントで動くため、PR に含まれるワークフローのファイルを使って実行されます。PR で `.github/workflows/`（検査を飛ばす条件を決める `wc-changes.yml` など）や `.github/actions/` を書き換えると、3 つの検査を常に `pass` や `skipping` にできてしまいます。検査の設定ファイルである `osv-scanner.toml` と `zizmor.yml` も PR に含まれるものが使われるため、同じように扱います。一方、gitleaks の設定と除外は PR のベースから読むため、PR で書き換えても `check-secrets` には効きません。

[check-pr.yaml]: ../.github/workflows/check-pr.yaml
[issue-vulnerabilities.yaml]: ../.github/workflows/issue-vulnerabilities.yaml
[merge-queue.yaml]: ../.github/workflows/merge-queue.yaml
[wc-changes.yml]: ../.github/workflows/wc-changes.yml
[OSV-Scanner]: https://google.github.io/osv-scanner/
[gitleaks]: https://github.com/gitleaks/gitleaks
[mise audit]: https://mise.jdx.dev/cli/audit.html
[zizmor]: https://docs.zizmor.sh/
