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

`mise bs` やテスト、ビルドを動かすと、PR に含まれる依存やスクリプトがそのまま実行されます。そのため、AI が他人の PR を手元で実行するときは、あらかじめ次の手順を守ります。

1. 他人の PR のコードを手元で実行すると、悪意のある処理までそのまま動いてしまうため、ユーザーから依頼されたときだけ実行します。なお、`pr-review` スキルでレビューを頼まれたときも、実行の依頼に含めます。
2. 検査に通っていない PR には、既知の脆弱性や秘密情報、危険なワークフローが含まれているおそれがあるため、`gh pr checks <PR 番号>` で `changes`、`check-vulnerabilities`、`check-secrets`、`check-actions-security` の状態を確かめます。別ファイルのワークフローを呼ぶジョブが実行されたときは、`changes / changes` や `check-secrets / check-secrets` のように表示されます。`check-vulnerabilities` と `check-actions-security` は `changes` の結果に応じて動くかどうかが決まるため、`changes` が失敗すると実行されずに `skipping` になります。そのため、`changes` が `pass` で、残りの 3 つが `pass` か `skipping` のときだけ実行に進みます。`fail` や `pending` がある場合や、CI が動いていない場合など、この条件を満たさないときは実行せず、通っていない検査をユーザーに伝えます。なお、`changes` が `pass` のときの `skipping` は、対象ファイルに変更がないことを表します。
3. 次のファイルを書き換えると、手順 2 の検査結果を変えたり、手元で任意のコマンドを動かしたりできるため、これらが変わっている PR では、変わったファイルを示したうえで、実行してよいかユーザーに確かめます。断られたら実行しません。
   - CI の設定: `.github/` 以下のすべてのファイル、ルートの `osv-scanner.toml`、`zizmor.yml`、`zizmor.yaml`
   - 依存とツール: 階層を問わず `pubspec.yaml`、`pubspec.lock`、`package.json`、`bun.lock`、`mise.toml`、`mise.lock`
   - スクリプトとフック: 階層を問わず `tools/`、`scripts/`、`hook/` の下のファイル、シェルスクリプト、`.husky/`、`build.yaml`
   - ビルドの設定: `android/` と `ios/` の下のファイル
4. 手順 2 の検査に通っており、手順 3 のファイルにも変更がなければ、実行まで依頼されているとみなせるため、ユーザーに確認せず実行してよいです。

手順 3 に CI の設定を含めているのは、設定が変わる PR では手順 2 の検査結果を信用できないためです。`check-pr` は `pull_request` イベントで動くため、PR に含まれるワークフローのファイルを使って実行されます。PR で `.github/workflows/`（検査を飛ばす条件を決める `wc-changes.yml` など）や `.github/actions/` を書き換えれば、手順 2 の検査を常に `pass` や `skipping` にできます。対象を `.github/` 以下のすべてにしているのは、検査結果に影響するファイルを PR ごとに見分けるより、漏れなく簡単に判定できるためです。CI では PR 側のファイルが使われるため、ルートの `osv-scanner.toml` と `zizmor.yml` も対象に含めています。CI の OSV-Scanner が調べるのはルートの `pubspec.lock` と `bun.lock` だけで、zizmor が調べるのは `.github` だけです。CI が読み込む設定はルートと `.github/` にあるものに限られるため、ほかの階層の `osv-scanner.toml` と `zizmor.yml` は対象にしていません。一方、gitleaks の設定と除外は PR のベースから読むので、PR で書き換えても `check-secrets` には効きません。

[check-pr.yaml]: ../.github/workflows/check-pr.yaml
[issue-vulnerabilities.yaml]: ../.github/workflows/issue-vulnerabilities.yaml
[merge-queue.yaml]: ../.github/workflows/merge-queue.yaml
[wc-changes.yml]: ../.github/workflows/wc-changes.yml
[OSV-Scanner]: https://google.github.io/osv-scanner/
[gitleaks]: https://github.com/gitleaks/gitleaks
[mise audit]: https://mise.jdx.dev/cli/audit.html
[zizmor]: https://docs.zizmor.sh/
