# セキュリティの検査

このドキュメントでは、CI で実行するセキュリティの検査と、他人の PR のコードを手元で実行する前に確かめることを説明します。

## CI の検査

| ジョブ                   | ワークフロー                        | 見ているもの                                                                                                                          |
| ------------------------ | ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `check-vulnerabilities`  | [check-pr.yaml]、[merge-queue.yaml] | [OSV-Scanner] で `pubspec.lock` と `bun.lock` の依存に既知の脆弱性がないかを調べます。PR のベースにない脆弱性が見つかると失敗します。 |
| `check-secrets`          | [check-pr.yaml]                     | [gitleaks] で、PR のベースから先端までのコミットに、トークンや鍵などの秘密の情報が含まれていないかを調べます。                        |
| `check-actions-security` | [check-pr.yaml]、[merge-queue.yaml] | [zizmor] で、`.github` の下のワークフローに、権限の与えすぎなどの危ない書き方がないかを調べます。                                     |
| `vulnerabilities`        | [issue-vulnerabilities.yaml]        | 毎週月曜日の朝 9:00（日本時間）に、既定ブランチの `pubspec.lock` と `bun.lock` を OSV-Scanner で調べ、結果を Issue にします。         |

- `check-vulnerabilities` と `check-actions-security` は、関係するファイルが変わったときだけ実行し、それ以外ではスキップします。対象のファイルは [wc-changes.yml] を見てください。
- `check-vulnerabilities` は、すでにある脆弱性では失敗しません。すでにある脆弱性は、[issue-vulnerabilities.yaml] が作る `vulnerability` ラベルの Issue で追います。
- どの検査も、PR のコードに悪意があるかどうかは判定しません。

## 他人の PR を手元で実行する前に

`mise bs`、テスト、ビルドでは、PR に含まれる依存やスクリプトがそのまま実行されます。そのため、AI は次を守ります。

1. 他人の PR のコードは、ユーザーに頼まれたときだけ手元で実行します。
2. 実行の前に、`gh pr checks <PR 番号>` で、上の `check-vulnerabilities`、`check-secrets`、`check-actions-security` の結果を確かめます。どれも `pass` か `skipping` であれば実行してよいです。`skipping` は、関係するファイルが変わっていないことを表します。
3. それ以外のとき（`fail` や `pending` の検査があるとき、CI が実行されていないときなど）は、実行しません。通っていない検査をユーザーに伝えます。

PR をレビューするときの決まりは、[pr-review スキルの「手元で実行する前に」](../.agents/skills/pr-review/SKILL.md#1-対象を取得する)を見てください。依存やスクリプトが変わる PR では、実行してよいかをユーザーに確かめます。

[check-pr.yaml]: ../.github/workflows/check-pr.yaml
[issue-vulnerabilities.yaml]: ../.github/workflows/issue-vulnerabilities.yaml
[merge-queue.yaml]: ../.github/workflows/merge-queue.yaml
[wc-changes.yml]: ../.github/workflows/wc-changes.yml
[OSV-Scanner]: https://google.github.io/osv-scanner/
[gitleaks]: https://github.com/gitleaks/gitleaks
[zizmor]: https://docs.zizmor.sh/
