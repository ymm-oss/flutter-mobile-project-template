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

1. 他人の PR のコードは、ユーザーから依頼されたときだけ手元で実行します。`pr-review` スキルでレビューを頼まれても、実行の依頼とはみなしません。
2. 実行の前に `gh pr checks <PR 番号>` で、`check-vulnerabilities`、`check-secrets`、`check-actions-security` の状態を確認します。3 つとも `pass` または `skipping` であれば実行できます（`skipping` は対象ファイルに変更がないことを意味します）。
3. それ以外の状態（`fail` や `pending` がある、CI が動いていないなど）のときは実行しません。通っていない検査をユーザーに伝えます。

PR レビュー時の決まりは、[pr-review スキルの「手元で実行する前に」](../.agents/skills/pr-review/SKILL.md#1-対象を取得する)を参照してください。検査が通っていても、実行する前には毎回、実行してよいかユーザーに確かめます。

[check-pr.yaml]: ../.github/workflows/check-pr.yaml
[issue-vulnerabilities.yaml]: ../.github/workflows/issue-vulnerabilities.yaml
[merge-queue.yaml]: ../.github/workflows/merge-queue.yaml
[wc-changes.yml]: ../.github/workflows/wc-changes.yml
[OSV-Scanner]: https://google.github.io/osv-scanner/
[gitleaks]: https://github.com/gitleaks/gitleaks
[mise audit]: https://mise.jdx.dev/cli/audit.html
[zizmor]: https://docs.zizmor.sh/
