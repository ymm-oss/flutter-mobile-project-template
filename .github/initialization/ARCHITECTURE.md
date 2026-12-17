---
title: "[初期セットアップ(任意)] アーキテクチャ設計"
labels:
  - initialization
  - optional
---

# プロジェクトのアーキテクチャの定義

このIssueは、本プロジェクトにおけるアーキテクチャ方針を具体的に定義し、その内容を `docs/ARCHITECTURE.md` に文書化することを目的としています。

## 背景

プロジェクトの初期段階で明確なアーキテクチャ方針を定めることは、開発効率の向上、コードの品質、保守性、拡張性を高める上で非常に重要です。
`docs/ARCHITECTURE.md` には、推奨されるディレクトリ構造やレイヤー・パッケージ構造の例が記載されています。

このIssueでは、これらの指針を参考にしつつ、プロジェクト固有の要件に合わせて、具体的なアーキテクチャルールを定義します。

## 参考ドキュメント

- アーキテクチャ (`docs/ARCHITECTURE.md`)
- レイヤー依存ルール定義 (`layers.yaml`)

## Todo

以下のタスクを実施し、プロジェクトのアーキテクチャ方針を確立してください。

- [ ] **基本方針の確認と調整**:
  - `docs/ARCHITECTURE.md` に記載されている「ディレクトリ構造」と「レイヤー・パッケージ構造」をチームでレビューし、プロジェクトへの適用について合意する。
  - 必要に応じて、プロジェクト固有の構造やルールを追加・修正する。
- [ ] **ディレクトリ構造の定義**:
  - `apps` フォルダ内の具体的な構成（例: `app`, `catalog`）を決定する。
  - `packages` フォルダ内の具体的な構成（例: `design_domain_ui`, `design_ui`, `design_theme`, `application`, `infrastructure`, `domain_model`, `domain_logic`）と、それぞれの責務を明確にする。
  - その他、プロジェクトに必要なディレクトリ構造があれば定義する。
- [ ] **レイヤー・パッケージ構造の定義**:
  - 各レイヤー（Presentation, CompositionRoot, Design, Application, Infrastructure, Domain）の具体的な責務範囲を明確にする。
  - プロジェクト固有のレイヤーやパッケージを追加・変更する場合は、`layers.yaml` の定義（`groups` / `layers` / `allow`）を更新する。
  - モジュール間の結合度を低く保つための指針を定める。
- [ ] **レイヤー依存の検査の扱いを決める**:
  - `layers.yaml` と `tools/layer_lint` は、テンプレートの初期構成に合わせた既定の検査。構成を変えたら `layers.yaml` を書き換え、`mise run gen` を実行する。
  - フィーチャーファーストなど `layers.yaml` で表しきれない構成にするときや、保守のコストが見合わないときは、下の「レイヤー依存の検査を外す」の手順で外す。
- [ ] **ドキュメントの更新**:
  - `layers.yaml` を更新した場合は、`mise run gen` を実行して `docs/ARCHITECTURE.md` のレイヤー図を再生成する。
  - 決定したアーキテクチャ方針（ディレクトリ構造、レイヤー・パッケージ構造、依存関係など）を `docs/ARCHITECTURE.md` に追記・更新する。
  - 必要に応じて、図や説明を最新の状態に保つ。
- [ ] **チーム内での共有とレビュー**:
  - 更新された `docs/ARCHITECTURE.md` の内容をチームメンバーに共有し、フィードバックを求める。
  - フィードバックを元に、ドキュメントを最終調整する。

**全てのタスクが完了したら、このIssueを閉じてください。**

## レイヤー依存の検査を外す

検査だけを止めて図の生成は残すときは、次を削除してください。`layers.yaml` と `tools/layer_lint` は残すため、図の生成と差分の検証は引き続き `mise run gen` と CI の diff-gen で動きます。

- [ ] ルートの [analysis_options.yaml] の `plugins` の `layer_lint`
- [ ] [scripts/check-layer-lint.sh]
- [ ] [mise.toml] の `check:layer_lint` タスク
- [ ] [.github/workflows/check-pr.yaml] と [.github/workflows/merge-queue.yaml] の `Check layer_lint and architecture diagram` ステップ
- [ ] [.github/workflows/wc-changes.yml] の `openapi` の `layers.yaml`・`tools/layer_lint/**` と、`src` の `mise.toml` のコメントの `check-layer-lint.sh`
- [ ] [docs/ARCHITECTURE.md] の「レイヤー・パッケージ構造」の自動検査の説明
- [ ] [AGENTS.md] の `check:layer_lint` と、「レイヤーと置き場所」の自動検査・`layer_import` の記述
- [ ] [docs/UPGRADE_FLUTTER.md] の `check:layer_lint` の手順と、`tools/layer_lint` の更新手順にあるプラグイン・`riverpod_lint` との依存解決の補足（手順の番号を振り直す。`tools/layer_lint` 自体の更新手順は残す）

丸ごと外すときは、次を削除してください。

- [ ] ルートの [analysis_options.yaml] の `plugins` の `layer_lint`
- [ ] [layers.yaml]
- [ ] `layers.yaml` を消すと、レイヤーのルールの記述もなくなる。ルールを文章で残すかを決める
- [ ] `tools/layer_lint` ディレクトリと [scripts/check-layer-lint.sh]
- [ ] [mise.toml] の `check:layer_lint` タスク、`clean` タスクの `tools/layer_lint/.dart_tool` の行、`bootstrap:ensure` のコメントの `tools/layer_lint`、`gen` タスクの `description` の `architecture diagram`
- [ ] ルートの [pubspec.yaml] の `gen:architecture` と、`gen`、`gen:diff:default`、`gen:diff:head` の `steps` の `gen:architecture`、`description` とコメントのレイヤー図
- [ ] [.github/workflows/check-pr.yaml] と [.github/workflows/merge-queue.yaml] の `Check layer_lint and architecture diagram` ステップ
- [ ] [.github/workflows/wc-changes.yml] の `layers.yaml`、`tools/layer_lint/**`、`tools/layer_lint/pubspec.lock` と、`gen` の `docs/ARCHITECTURE.md` の行、`mise.toml` のコメントの `check-layer-lint.sh`
- [ ] [docs/ARCHITECTURE.md] の `LAYER_DIAGRAM` のマーカーと生成の注記、「レイヤー・パッケージ構造」の自動生成と自動検査の説明。図は残し、以後は手で直す
- [ ] [AGENTS.md] の `check:layer_lint`、「生成されたファイル」の `layers.yaml`、「レイヤーと置き場所」の `layers.yaml` と `layer_import` の記述
- [ ] [docs/UPGRADE_FLUTTER.md] の `tools/layer_lint` と `check:layer_lint` の手順。手順の番号と、NOTE が参照する手順の番号を振り直す
- [ ] [docs/CI.md] の `tools/layer_lint` とレイヤー図の生成の記述
- [ ] ほかに `tools/layer_lint` を参照している箇所（bootstrap とテストのスクリプト、`.claude/hooks`、CI の composite action、脆弱性スキャンと diff-gen のワークフローなど）。ディレクトリを消せば飛ばされるが、残骸として消す

削除したら、残りがないことを確かめてから、`mise bs` と `mise run check` を実行してください。

```shell
git grep -n -E 'layer_lint|layer-lint|layer_import|layers\.yaml|LAYER_DIAGRAM|gen:architecture|レイヤー図|architecture diagram'
```

<!-- Links -->

[analysis_options.yaml]: ../blob/main/analysis_options.yaml
[layers.yaml]: ../blob/main/layers.yaml
[scripts/check-layer-lint.sh]: ../blob/main/scripts/check-layer-lint.sh
[mise.toml]: ../blob/main/mise.toml
[pubspec.yaml]: ../blob/main/pubspec.yaml
[AGENTS.md]: ../blob/main/AGENTS.md
[docs/ARCHITECTURE.md]: ../blob/main/docs/ARCHITECTURE.md
[docs/UPGRADE_FLUTTER.md]: ../blob/main/docs/UPGRADE_FLUTTER.md
[docs/CI.md]: ../blob/main/docs/CI.md
[.github/workflows/check-pr.yaml]: ../blob/main/.github/workflows/check-pr.yaml
[.github/workflows/merge-queue.yaml]: ../blob/main/.github/workflows/merge-queue.yaml
[.github/workflows/wc-changes.yml]: ../blob/main/.github/workflows/wc-changes.yml
