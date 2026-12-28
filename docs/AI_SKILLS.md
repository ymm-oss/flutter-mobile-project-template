# AI スキルの配置

Cursor、GitHub Copilot、Claude Code で共有するスキルは `.agents/skills/` の一箇所に置く。ここが共有スキルの置き場である。ホームディレクトリの個人設定ではなく、リポジトリで管理し、clone したメンバーが同じスキルを使えるようにする。自前のスキルは `.agents/skills/` に実体を置いてコミットする。公式の Dart / Flutter スキルは `mise.toml` の `[skills]` で版を固定し、`mise bs` が各自の環境の `.agents/skills/` に symlink を作る。

このドキュメントは、配置とツールごとの読み取り方、公式の Dart / Flutter スキルの取り込み方を決める。

## ツールごとの読み取り

| ツール         | 読み取る場所                     | このリポジトリでの対応                                   |
| -------------- | -------------------------------- | -------------------------------------------------------- |
| Cursor         | `.agents/skills/`                | 実体を直接読む。`.cursor/skills` は作らない              |
| GitHub Copilot | `.agents/skills/`                | 実体を直接読む。`.copilot/skills` は作らない             |
| Claude Code    | `.claude/skills/<name>/SKILL.md` | `.claude/skills` を `.agents/skills` への symlink にする |
| OpenAI Codex   | `.agents/skills/`                | 実体を直接読む。追加の symlink は作らない                |

Copilot は VS Code の Agent Mode に加え、Copilot CLI、Cloud Agent、Code Review でも `.agents/skills/` を読む。`chat.agentSkillsLocations` の追加設定はしない。

Claude Code 用には、`.claude/skills` ディレクトリそのものを `../.agents/skills` への symlink にする。スキルを追加や削除しても、リンクを張り直す必要はない。

`.claude/skills/` には Claude Code 専用のスキルを置けない。置いたものは `.agents/skills/` に入り、ほかのツールからも見える。Claude Code 専用のスキルが必要になったら、スキルごとの symlink に切り替えるかを改めて検討する。

Cursor は互換のため `.claude/skills/` も探索する。`.agents/skills/` と symlink の両方が見えると、スキル一覧に同じスキルが二度出る可能性がある。一覧が二重になる場合は、そのツールの表示を確認して Issue にする。

## ディレクトリ

```text
.agents/skills/repo-*/SKILL.md    # このリポジトリで書くスキルの実体。編集はここだけ
.agents/skills/dart-*             # 公式の Dart スキル。mise が作る symlink。コミットしない
.agents/skills/flutter-*          # 公式の Flutter スキル。mise が作る symlink。コミットしない
.agents/skills/.mise-skills.json  # mise が作った symlink の記録。コミットしない
mise.toml                         # 公式スキルの宣言（[skills]）
mise.lock                         # 公式スキルのコミット SHA とチェックサム
.claude/skills                    # ../.agents/skills への symlink
.cursor/rules/*.mdc               # Cursor 固有の手順
AGENTS.md                         # すべてのツールが常に読む規約
```

このリポジトリで書くスキルには、共通のプレフィックス `repo-` を付ける（例: `repo-pr-creation`、`repo-pr-review`）。取り込み元や個人の環境（`~/.claude/skills/` など）にあるスキルと名前がぶつかるのを防ぎ、このリポジトリ向けの手順であることを一覧で見分けられるようにするためである。プロジェクト固有の名前にせず `repo-` を使うことで、このテンプレートから作成したプロジェクトでも、プレフィックスを付け替えずにそのまま使える。

次のプレフィックスは外から取り込むスキル用に空けておき、このリポジトリで書くスキルには使わない。

| プレフィックス | 用途                                        |
| -------------- | ------------------------------------------- |
| `dart-`        | 公式の Dart スキル                          |
| `flutter-`     | 公式の Flutter スキル                       |
| `fsl` / `fsl-` | 仕様の形式化ツール（`ymm-oss/fsl`）のスキル |

このリポジトリで書くスキルがこれらのプレフィックスを使う場合や、`repo-` で始まらない場合は、`scripts/sync-ai-skills.sh --check` でエラーになる。`mise skills sync` が作った symlink は、この検査の対象にしない。

`SKILL.md` の先頭には `name` と `description` を書く。`name` はディレクトリ名と一致させ、小文字・数字・ハイフンだけを使う。`description` は、どの依頼でそのスキルを使うかを 1 行で書く。`>` や `|` を使った複数行の書き方はしない。

## AGENTS.md と Cursor Rules との境界

スキルは、依頼されたときに読む作業手順である。アーキテクチャや命名のように、スキルが選ばれなくても守る規約は、すべてのツールが常に読む `AGENTS.md` に書く。`AGENTS.md` には、AI がコードから分からず、間違えやすいことだけを書き、短く保つ。

| ファイル                | 扱い                                        | 理由                                               |
| ----------------------- | ------------------------------------------- | -------------------------------------------------- |
| `architecture-rule.mdc` | `AGENTS.md` へ移した                        | レイヤー責務は、スキルの選択に依存させない制約     |
| `branch-rule.mdc`       | `AGENTS.md` へ移した                        | ブランチの命名は、作業のたびに参照する規約         |
| `memory.mdc`            | `.cursor/rules/` に残す                     | `.cursor/memories/` への保存は Cursor 固有の操作   |
| `pr-creation-rule.mdc`  | `.agents/skills/repo-pr-creation/` へ移した | プルリクエスト作成は、依頼されたときに実行する手順 |

`CLAUDE.md` は置かない。Claude Code は v2.1.277 以降、`CLAUDE.md` がなければ `AGENTS.md` を読む。

`repo-pr-creation` は現在のリポジトリに対してプルリクエストを作る。以前のルールにあった `owner: yumemi-inc` の固定は、テンプレートから作成したリポジトリでは成り立たないため、スキルには引き継がない。

## スキルの追加と削除

このリポジトリのスキルは、`.agents/skills/repo-<name>/SKILL.md` を追加または削除してコミットする。`.claude/skills` は symlink なので、ほかに作業はいらない。

`.claude/skills` の symlink が壊れたときは、リポジトリのルートで次を実行する。

```shell
scripts/sync-ai-skills.sh
```

スクリプトは `.claude/skills` を `../.agents/skills` への symlink に戻す。`.claude/skills` が実ディレクトリになっている場合は、スクリプトが作ったコピーと空のディレクトリだけを置き換え、それ以外は削除せずにエラーで止まる。

確認だけ行う場合は `scripts/sync-ai-skills.sh --check` を使う。不一致があると終了コード 1 で終わり、ファイルは変更しない。CI は同じコマンドで、`.claude/skills` の symlink と、このリポジトリのスキルの名前のプレフィックス、`SKILL.md` の `name` / `description` を検査する。

公式の Dart / Flutter スキルを加えるときは、下の「公式の Dart / Flutter スキル」の手順に従う。`.claude/skills` の作業はいらない。

## 公式の Dart / Flutter スキル

Dart と Flutter の公式スキルは、依存パッケージに同梱されていないため、`mise.toml` の `[skills]` にスキルごとに宣言する。取り込み元のコミット SHA と blake3 チェックサムは `mise.lock` に記録する。`mise bs` が `mise install --locked` と `mise skills sync --prune` を実行し、`.agents/skills/` に symlink を作る。スキル本体は `~/.local/share/mise/skills/` に置かれ、リポジトリには含めない。

| 取り込み元                                 | 取り込むスキル              | 理由                                                                     |
| ------------------------------------------ | --------------------------- | ------------------------------------------------------------------------ |
| <https://github.com/dart-lang/skills>      | `dart-*`（宣言したもの）    | Dart スキルの正本                                                        |
| <https://github.com/flutter/agent-plugins> | `flutter-*`（宣言したもの） | 同じリポジトリの `dart-*` は Dart 側の写しで、修正が遅れることがあるため |

`path` には `skills/*` のようなワイルドカードを使わず、スキルごとに `[skills.<name>]` を書く。上流に追加されたスキルが、確認なしに取り込まれるのを防ぐためである。`ref` は `main` にし、取り込むコミットは `mise.lock` で固定する。

`[skills]` は mise の実験的な機能のため、`mise.toml` で `experimental = true` にしている。`min_version` は、`mise.lock` にスキルを記録でき、`mise skills sync` がある版に合わせている。

### mise.toml と mise.lock

`mise.toml` と `mise.lock` は一緒にコミットする。`.agents/skills/` の公式スキルの symlink と `.mise-skills.json` はコミットしない。`git worktree` では mise が `.git/info/exclude` を更新しないため、`.gitignore` でも除外している。

公式スキル本体は手で編集しない。本体は他の作業ツリーとも共有される。

### 更新

リポジトリのルートで次を実行し、更新を確認する。このコマンドはファイルを変更しない。`mise outdated` でも確認できる。

```shell
mise skills upgrade --dry-run
```

更新するときは次を実行する。`mise.lock` が更新される。続けて `mise bs`（または `mise skills sync --prune`）で symlink を張り直す。

```shell
mise skills upgrade
mise bs
```

個別に更新するときは `mise skills upgrade <name>` を使う。

- `mise upgrade` をツール名なしで実行すると、公式スキルも更新される。ツールを更新するときはツール名を指定し、スキルの更新とは別のプルリクエストにする。
- プルリクエストの差分は `mise.lock` の `commit` と `checksum` だけになる。レビューでは、取り込み元リポジトリの `https://github.com/<owner>/<repo>/compare/<旧 SHA>...<新 SHA>` を開き、公式スキルの本文を読む。公式スキルはエージェントが従う指示そのものである。
- 上流に追加されたスキルは `mise skills upgrade` に出ない。取り込み元リポジトリの `skills/` を見て、取り込むか判断する。

### スキルの追加

`mise.toml` に `[skills.<name>]` を書き、`mise lock` で `mise.lock` に記録してから `mise bs` を実行する。`mise bs` は `--locked` で取得するため、`mise.lock` にないスキルは取り込めない。`mise.toml` と `mise.lock` の差分をプルリクエストにする。

```toml
[skills.dart-add-unit-test]
source = "github:dart-lang/skills"
path = "skills/dart-add-unit-test"
ref = "main"
```

### 外した公式スキル

公式スキルは、一般的な Dart / Flutter プロジェクト向けに書かれている。エージェントは `description` を見てスキルを自動で使うため、このリポジトリの技術選定や構成と食い違うスキルは取り込まない。`AGENTS.md` に優先順位を書いても、食い違う手順を読ませれば守られにくくなる。

| スキル                                      | 外した理由                                                   |
| ------------------------------------------- | ------------------------------------------------------------ |
| `flutter-use-http-package`                  | HTTP 通信には dio を使う                                     |
| `flutter-implement-json-serialization`      | JSON の変換は freezed と json_serializable で生成する        |
| `flutter-setup-localization`                | 多言語対応には slang を使う                                  |
| `flutter-apply-architecture-best-practices` | レイヤー構成が [アーキテクチャ] のパッケージ構成と一致しない |

外したスキルは `mise.toml` に書かない。取り込み済みのスキルを外すときは、`mise.toml` から `[skills.<name>]` を消し、`mise lock` と `mise bs` を実行する。`--prune` により symlink も消える。

残した公式スキルとこのリポジトリの決まりが異なる場合は、[AGENTS.md] と [アーキテクチャ] を優先する。

公式スキルはこのリポジトリに合わせて書き換えない。書き換えると上流の更新を取り込めなくなる。補足が必要な場合は、[AGENTS.md] かドキュメントに書く。

### Dart and Flutter MCP Server を前提にするスキル

次の公式スキルは、Dart and Flutter MCP Server のツールを前提にしている。Server を有効にしていないと、スキルが呼ぶツールが存在しない。有効にする手順は [MCP Server の設定] を見る。

| スキル                         | 前提にしているツール                                                                                                                     |
| ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `dart-fix-runtime-errors`      | `description` に `get_runtime_errors`、`lsp`、`hot_reload` とある。本文は `dart analyze` と `dart fix` の CLI の手順で、ツールは呼ばない |
| `flutter-add-integration-test` | `launch_app`、`get_widget_tree`、`tap` など。`get_widget_tree` は `widget_inspector` の、`tap` は `flutter_driver_command` のコマンド    |
| `flutter-fix-layout-issues`    | `description` に MCP のツールを使うとある。ツール名は書かれていない                                                                      |

`dart-fix-runtime-errors` と `flutter-fix-layout-issues` は、`description` だけが Server のツールに触れている。エージェントは `description` を見てスキルを選ぶため、この表に載せている。

`flutter-add-integration-test` の `launch_app` は既定では無効なため、このスキルを使うときは Server の起動時に `--enable flutter_app_lifecycle` を足す。`tap` などは、アプリが Flutter Driver の拡張を有効にしていないと使えない。Flutter Driver の拡張は Marionette と同じ entrypoint では使えない（[MCP Server の設定] の「Flutter Driver の制約」）。

`dart-run-static-analysis` と `dart-use-ffigen` も Server のツールに触れるが、Server がなければ CLI や pub.dev で同じことをするよう書かれており、前提にはしていない。

### 検査の対象外

公式スキルは上流の書式のまま取り込む。そのため、次の検査からは公式スキルを外す。

- `scripts/sync-ai-skills.sh --check` の `repo-` プレフィックスと `name` / `description` の検査。対象は `.mise-skills.json` に記録された symlink
- dprint（`.agents/skills/dart-*`、`.agents/skills/flutter-*`、`.agents/skills/.mise-skills.json`）
- cspell（`.agents/skills/dart-*/**`、`.agents/skills/flutter-*/**`）

内容の一致は、mise が取得時に `mise.lock` のチェックサムで照合する。`scripts/sync-ai-skills.sh --check` は `.mise-skills.json` との一致を検査し、リンク切れ、未記録の symlink、`dart-*` / `flutter-*` の実ディレクトリ、Git に登録された symlink をエラーにする。`.mise-skills.json` の読み込みに `jq` を使う。

Dart の例のファイルは、ドットで始まるディレクトリにあるため `dart analyze` の対象にならない。

## Windows

Git は `core.symlinks=false` のとき、symlink をリンクではなく、リンク先のパスが書かれた通常ファイルとして checkout する。Windows ではこの設定が既定になることがあり、そのファイルのままだと Claude Code は `.claude/skills` を読めない。Cursor と Copilot は `.agents/skills/` を直接読むため、この影響を受けない。公式スキルは、Windows では `mise skills sync` がディレクトリジャンクションで配置する。

symlink を使う場合は、次を満たしてから clone する。

1. Windows の開発者モードを有効にするか、symlink を作成できる権限で Git を動かす。
2. `git config --global core.symlinks true` を設定する。

すでに clone 済みで `.claude/skills` がパス文字列のファイルになっている場合は、開発者モードを有効にしたうえで、リポジトリのルートで次を実行する。clone 時に symlink を作れなかったリポジトリには `core.symlinks=false` が書き込まれており、`--global` の設定より優先されるため、リポジトリ側の設定も変える。

```shell
git config core.symlinks true
scripts/sync-ai-skills.sh
```

symlink を作成できない環境では、同じスクリプトが `.claude/skills` を `.agents/skills` のコピーとして復元する。これはその環境で Claude Code が読むための一時的な復元である。

- コピーはコミットしない。`git status` では `.claude/skills` が変更として表示される。
- コピー側は編集しない。編集は `.agents/skills/` に行い、スクリプトを再実行する。
- スキルを追加、削除、変更したあとは、その環境でもスクリプトを再実行する。コピーは自動では追従しない。

<!-- Links -->

[AGENTS.md]: ../AGENTS.md
[アーキテクチャ]: ARCHITECTURE.md
[MCP Server の設定]: SETUP_MCP_SERVER.md#dart-and-flutter-mcp-server
