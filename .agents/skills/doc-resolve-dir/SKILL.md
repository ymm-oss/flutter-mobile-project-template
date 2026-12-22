---
name: doc-resolve-dir
description: .doc_structure.yaml から文書の作成先・検索対象ディレクトリ・Feature・既存文書の場所や種別を調べるときに使う。
argument-hint: "<操作> [名前=値 ...]"
user-invocable: false
---

# doc-resolve-dir

プロジェクトの `.doc_structure.yaml` を読み取り、文書の置き場を解決する。設定やディレクトリは作成・変更しない。

呼び出し側は Skill ツールに `dir-of doc_type=adr feature=artifact-id-system` のような引数を渡す。

## 実行

`$ARGUMENTS` の操作と名前付き引数を下表に従って CLI オプションに変換する。操作なし・不明な引数・必須値不足の場合は、使い方または不足している引数を伝える。

```shell
mise exec python -- python .doc-link/scripts/resolve_doc_structure.py --project-root .
```

プロジェクトルートで、上のコマンドの末尾に表のオプションだけを追加する。値はそれぞれシェルで安全に引用し、`$ARGUMENTS` 全体をコマンドに連結しない。`docs:setup` や仮想環境は不要。

| 操作             | CLI オプション（`[]` は任意）                                                         |
| ---------------- | ------------------------------------------------------------------------------------- |
| `dir-of`         | `--dir-of <doc_type> [--feature <feature>]`                                           |
| `decide-feature` | `--decide-feature-for <doc_type> [--feature <feature>] [--source-path <source-path>]` |
| `find-in`        | `--find-in <doc_type> --name <name>`                                                  |
| `feature-of`     | `--feature-of <path>`                                                                 |
| `match-path`     | `--match-path <path>`                                                                 |
| `files`          | `--type <rules\|specs\|all>` または `--doc-type <doc_type>`                           |
| `search-dirs`    | `--search-dirs --category <rules\|specs>`                                             |
| `spec-root`      | `--spec-root <alias>`                                                                 |

`category=rules` / `category=specs` は、`dir-of`、`decide-feature`、`find-in`、`feature-of`、`match-path`、および `files` の `doc_type` 指定で `--category` に対応する。これらの操作では省略時は `specs`。`files category=all` は `--type all` にする。

JSON の結果から、解決したパスや種別を返す。`search-dirs` は `dirs` と `exclude` を両方示す。`dir-of` が返すパスは宣言された作成先であり、実在を保証しない。`decision: ask` や候補が複数ある場合は候補を示し、推測で選ばない。設定が無い場合は `doc-make-structure` を案内して止まる。`status: error` の理由を伝え、設定や既定のパスを勝手に補わない。
