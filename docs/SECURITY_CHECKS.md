# セキュリティ検査

このドキュメントでは、CI で行うセキュリティ検査と、他人の PR のコードを手元で実行する前の確認手順をまとめる。

## CI の検査

| ジョブ                   | ワークフロー                        | 見ているもの                                                                                                                                                                                         |
| ------------------------ | ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `check-vulnerabilities`  | [check-pr.yaml]、[merge-queue.yaml] | [OSV-Scanner] で `pubspec.lock`、`bun.lock`、`tools/launcher_icons/pubspec.lock` の依存を、[mise audit] で `mise.toml` のツールを調べる。PR のベースになかった脆弱性が見つかると失敗する。           |
| `check-secrets`          | [check-pr.yaml]、[merge-queue.yaml] | [gitleaks] で、ベースから先端までのコミットにトークンや鍵などの秘密情報が含まれていないかを調べる。                                                                                                  |
| `check-actions-security` | [check-pr.yaml]、[merge-queue.yaml] | [zizmor] で、`.github` 以下のワークフローに権限の与えすぎなどの危険な記述がないかを調べる。                                                                                                          |
| `vulnerabilities`        | [issue-vulnerabilities.yaml]        | 毎週月曜日の朝 9:00（日本時間）に、既定ブランチの `pubspec.lock`、`bun.lock`、`tools/launcher_icons/pubspec.lock` を OSV-Scanner で、`mise.toml` のツールを mise audit で調べ、結果を Issue にする。 |

検査の前提は次のとおりである。

- `check-vulnerabilities` と `check-actions-security` は、対象のファイルに変更があるときだけ動き、それ以外はスキップする。対象ファイルは [wc-changes.yml] を参照する。
- `check-vulnerabilities` は、すでにある脆弱性では失敗しない。既存の脆弱性は [issue-vulnerabilities.yaml] が作る `vulnerability` ラベルの Issue で追う。
- どの検査も、PR のコードに悪意があるかどうかまでは判定できない。PR に含まれる `mise.toml` も、mise が読み込むとコードとして実行される。レビュー時に確認すべき点は、[CI の「PR のコードを実行するジョブ」](./CI.md#pr-のコードを実行するジョブ)を参照する。

## 他人の PR を手元で実行する前の手順

他人の PR とは、作成者（`author`）が `gh` のログインユーザー（`gh api user --jq .login`）以外の PR で、Dependabot などの bot の PR も含む。依存の取得（`mise bs` など）、コード生成、解析、フォーマット、テスト、ビルドなどでは、他人の PR の依存、スクリプト、`mise.toml` が手元で実行され、悪意のある処理も動いてしまう。そのため、AI は次の手順に従う。

1. ユーザーから依頼されたときだけ実行する。`pr-review` スキルでのレビュー依頼も、実行の依頼に含める。
2. `gh pr checks <PR 番号>` で `changes`、`check-vulnerabilities`、`check-secrets`、`check-actions-security` を確かめる。実行されたジョブは `changes / changes` や `check-secrets / check-secrets` のように表示されることがある。`check-vulnerabilities` と `check-actions-security` は、対象ファイルに変更がないときだけでなく、`changes` が失敗したときも `skipping` になる。そのため、`changes` が `pass` で、残りの 3 つが `pass` か `skipping` のときだけ次へ進む。4 つのうち 1 つでも `fail` や `pending` があるか、どれかが一覧にないとき（CI が動いていない場合も含む）は実行せず、通っていない検査や一覧にない検査をユーザーに伝える。
3. 次のファイルを書き換えると、手順 2 の検査結果を変えたり、手元で任意のコマンドを実行したりできる。そのため、これらに変更がある PR では、変わったファイルを示して、実行してよいかユーザーに確かめる。断られたら実行しない。CI の設定以外は、どの階層にあっても対象である。
   - CI の設定（ルートにあるものだけ）: `.github/` 以下のすべてのファイル、`osv-scanner.toml`、`zizmor.yml`、`zizmor.yaml`
   - 依存とツール: `pubspec.yaml`、`pubspec.lock`、`package.json`、`bun.lock`、`mise.toml`、`mise.lock`
   - スクリプトとフック: `tools/`、`scripts/`、`hook/`、`.husky/` の下のファイル、シェルスクリプト、`build.yaml`
   - ビルドの設定: `android/` と `ios/` の下のファイル（`apps/app/android/` など）
4. 手順 2 の条件を満たし、手順 3 のファイルに変更がなければ、ユーザーに確認せず実行してよい。

手順 3 の「CI の設定」の範囲は、次の理由で決めている。

- CI の検査は PR に含まれるワークフローと設定で動くため、`.github/` 以下は、どのファイルが検査結果に影響するかを見分けず、すべて対象にする。
- CI が読む設定は、ルートと `.github/` のほかには `tools/launcher_icons/osv-scanner.toml` だけであり、これは `tools/` の下のファイルとしてすでに対象になっている。それ以外の階層の `osv-scanner.toml`、`zizmor.yml`、`zizmor.yaml` は CI に読まれないため、対象にしない。
- gitleaks の設定は PR のベースから読まれ、PR で書き換えても `check-secrets` に効かないので、対象にしない。

[check-pr.yaml]: ../.github/workflows/check-pr.yaml
[issue-vulnerabilities.yaml]: ../.github/workflows/issue-vulnerabilities.yaml
[merge-queue.yaml]: ../.github/workflows/merge-queue.yaml
[wc-changes.yml]: ../.github/workflows/wc-changes.yml
[OSV-Scanner]: https://google.github.io/osv-scanner/
[gitleaks]: https://github.com/gitleaks/gitleaks
[mise audit]: https://mise.jdx.dev/cli/audit.html
[zizmor]: https://docs.zizmor.sh/
