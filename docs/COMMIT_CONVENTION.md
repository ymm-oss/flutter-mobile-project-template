# コミットメッセージ規約

このプロジェクトでは、[`@commitlint/config-conventional`]に基づいたコミットメッセージのフォーマットを採用しています。
詳細なルールについては、[`commitlint`]の設定ファイル（`.commitlintrc.yaml`）や[`@commitlint/config-conventional`]を参照してください。

## フォーマット

```text
<type>(<scope>): <description>

[optional body]

[optional footer(s)]
```

件名（`<description>`）の大文字小文字は問いません。日本語の件名が中心のため、`MCP` や `Flutter` などの英単語から始めてもかまいません。

### コミットタイプ

コミットタイプは以下の通りです：

- `feat`: 新機能
- `fix`: バグ修正
- `docs`: ドキュメントのみの変更
- `style`: コードの意味に影響を与えない変更（空白、フォーマット、セミコロンの欠落など）
- `refactor`: リファクタリング（バグ修正や機能追加ではない）
- `perf`: パフォーマンス改善
- `test`: テストの追加や既存のテストの修正
- `build`: ビルドシステムや外部依存関係の変更
- `ci`: CI設定ファイルやスクリプトの変更
- `chore`: その他の変更（ビルドプロセスやツールの変更など）
- `revert`: 以前のコミットの取り消し

## 例

### シンプルな例

```text
feat: ログイン画面にパスワード表示トグルを追加
```

```text
fix: ユーザー名のバリデーションエラーを修正
```

```text
docs: インストール手順を更新
```

### スコープを使用した例

```text
feat(auth): パスワードリセット機能を追加
```

```text
fix(api): ユーザー情報取得APIのエラーハンドリングを修正
```

### 本文とフッターを使用した例

```text
feat(auth): パスワードリセット機能を追加

ユーザーがパスワードを忘れた場合に、メールでリセットリンクを送信する機能を追加しました。
BREAKING CHANGE: パスワードリセットのエンドポイントが変更されました。
```

```text
fix(api): ユーザー情報取得APIのエラーハンドリングを修正

ユーザー情報取得APIで、ユーザーが存在しない場合に適切なエラーメッセージを返すように修正しました。
関連するチケット: #123
```

## 自動検証

このプロジェクトでは、[`husky`]を使用してコミットメッセージの自動検証を設定しています。
[`husky`]によってコミット時に自動で[`commitlint`]のチェックが実行され、規約に従っていない場合はコミットが拒否されます。

また、コミットの前にステージしたファイルを以下のように検査し、違反があればコミットを止めます。
自動では直さないため、表示されたコマンドで直してからコミットし直してください。

| 検査           | 対象                               | 直すコマンド  |
| -------------- | ---------------------------------- | ------------- |
| `dart format`  | `*.dart`（自動生成ファイルを除く） | `dart format` |
| `dprint check` | [`dprint.jsonc`] の対象            | `dprint fmt`  |
| `cspell lint`  | [`cspell.jsonc`] の対象            | -             |
| `betterleaks`  | すべてのファイル                   | -             |

部分的にステージしたファイル（`git add -p` など）は、ステージした内容ではなく作業ツリーの内容を検査します。

急ぎのときは、`git commit --no-verify` で検査を飛ばせます。
ただし、コミットメッセージの検査も飛ばされます。
ファイルの検査の違反は CI で検出されますが、コミットメッセージは CI では検査しません。

CI の `betterleaks` は、`.betterleaks.toml` と `.betterleaksignore` を PR の base のコミットから読みます。
マージキューでは、直前のエントリのマージ結果（キューの先頭のエントリでは `main` の先端）から読みます。
PR で足したり変えたりした設定と除外は、マージされるまで CI では使われません。
`.gitattributes` と行コメントの `betterleaks:allow`、`gitleaks:allow` は使いません。
`.betterleaks.toml` の `[extend] path` で別のファイルを読むと、CI の検査は失敗します。

コミットの前に実行する `betterleaks` は、作業ツリーの `.betterleaks.toml`、`.betterleaksignore`、`betterleaks:allow`、`gitleaks:allow` を使います。
そのため、PR で足した除外は手元では効いても CI では効きません。

### 秘密情報ではない値が検出されたとき

CI の `betterleaks` が秘密情報ではない値（テスト用のダミーの値など）を検出したら、次の順で除外します。
CI を無視してマージする必要はありません。

1. 除外だけを足す PR を別に作り、マージします。
   この PR には検出されたコミットが入っていないので、CI は通ります。
2. 元の PR に push するか、Update branch で更新します。
   CI を再実行するだけでは、除外は反映されません。
   CI が設定を読む base のコミットは、PR を最後に更新したときのものに決まるためです。

特定の値だけを除外するときは、値の指紋（fingerprint）を `.betterleaksignore` に 1 行ずつ書きます。
`#` で始まる行はコメントになります。
指紋は値だけから決まるので、rebase したり、同じ値を別の行やファイルに書いたりしても効きます。
指紋は、元の PR のブランチで次のコマンドを実行し、除外する検出の `match.fingerprint` から写します。
どの検出かは、`location.path` と `location.start_line` で見分けます。
検出される範囲は引用符やユーザー名を含むことがあり、値を手で切り出して指紋を作ると一致しない場合があります。

```bash
mise exec -- betterleaks git --revision=origin/main..HEAD --include=merges --config .betterleaks.toml --redact --no-banner -o -
```

特定のルールだけをパスで除外するときは、[`.betterleaks.toml`] の `filter` に条件を足します。
ほかのルールの検査は続くので、同じファイルに混ざった別の秘密情報は検出されます。

ファイルやディレクトリごと除外するときは、[`.betterleaks.toml`] の `[extend]` より前に `prefilter` を足します。
除外したファイルでは、どの秘密情報も検出されなくなります。

```toml
prefilter = '''
matchesAny(attributes["path"], [`^test/fixtures/`])
'''
```

`[extend] useDefault = true` は消さないでください。
消すと betterleaks の既定のルールが使われなくなり、ほかの秘密情報も検出されなくなります。

<!-- Links -->

[`@commitlint/config-conventional`]: https://github.com/conventional-changelog/commitlint/tree/master/%40commitlint/config-conventional
[`husky`]: https://typicode.github.io/husky/
[`commitlint`]: https://commitlint.js.org/
[`dprint.jsonc`]: ../dprint.jsonc
[`cspell.jsonc`]: ../cspell.jsonc
[`.betterleaks.toml`]: ../.betterleaks.toml
