# 文書構成案の作り方

## 分類と範囲

- `rules` は開発ルール・規約、`specs` は要件・設計・ADR など。`root_dirs` は採用するディレクトリ、`doc_types_map` は置き場所を解決するための分類。分類キーのパスは `root_dirs` と同じ表記にする。
- 現物の配置を優先する。`requirements/` は `requirement`、`design/` は `design`、`adr/` は `adr`、`glossary/` は `glossary`、`plan/` は `plan` の候補。実装計画は置き場所を宣言しても `patterns.exclude` で索引対象から外す。参考資料や同梱文書を管理しない場合も対象に含めないか、対象の親ディレクトリを採るなら明示的に除外する。
- Feature ごとに配置が繰り返される場合にだけ、深さに合う `*` または `**` を提案する。共通の置き場所が確認できなければ、確認できたパスを個別に指定する。平坦な構成なら glob は不要。
- パスはプロジェクトルート相対で書く。リポジトリルート `.` を既定値にしない。トップレベルの `README.md` など単独ファイルだけを扱うなら、広いディレクトリを宣言する代わりに、文書 CLI のファイル指定を案内する。
- 文書がまだない場合は将来の置き場所を提案するが、ディレクトリは作らない。使わない分類を無理に埋めず、実際に使う `--scope` を案内する。

例（Feature を 1 階層で管理する場合。実際のパスに合わせる）:

```yaml
# doc_structure_version: 3.0
rules:
  root_dirs:
    - docs/rules/
  doc_types_map:
    docs/rules/: rule
  patterns:
    target_glob: "**/*.md"
    exclude: []
specs:
  root_dirs:
    - "docs/specs/*/requirements/"
    - "docs/specs/*/design/"
    - "docs/specs/*/adr/"
    - "docs/specs/*/plan/"
  doc_types_map:
    "docs/specs/*/requirements/": requirement
    "docs/specs/*/design/": design
    "docs/specs/*/adr/": adr
    "docs/specs/*/plan/": plan
  patterns:
    target_glob: "**/*.md"
    exclude:
      - plan
```

## 検証

承認に出す案は一時ファイルを `--doc-structure` に渡して検証できる。保存後は `--doc-structure` を省き、採用した分類それぞれを同じ方法で確かめる。結果の `dirs` と `exclude` を提示した範囲と照合する。`--search-dirs` は設定を検証するだけで、文書の索引構築や変更は行わない。

```sh
mise exec python -- python .doc-link/scripts/resolve_doc_structure.py --project-root . --search-dirs --category specs
mise exec python -- python .doc-link/scripts/resolve_doc_structure.py --project-root . --search-dirs --category rules
```
