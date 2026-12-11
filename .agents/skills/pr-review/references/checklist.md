# このリポジトリで見落としやすいこと

差分が項目の条件に当たるときに、その項目を確かめる。

載せるのは、漏れても CI（analyze で動く yumemi_lints と riverpod_lint を含む）が検出しないものだけである。CI が検出するものと、`docs/` に書かれた設計の原則（レイヤーの責務、モデルの設計など）は載せない。設計の原則は SKILL.md の手順のとおり `docs/` を読んで確かめる。

## 依存とビルドの設定

- デバッグ用や開発用のパッケージを `apps/app`、`packages/debug`、`packages/mock_server` の依存に足したら、`scripts/check-debug-tree-shaking.sh` の `forbidden_libraries` にも足したか。この検査は `forbidden_libraries` に書いたパッケージしか見ないので、書き忘れたパッケージが release ビルドに入っても CI は通る。
- 生成した仕様書の定数（`embedded_mock_spec.g.dart`）を参照するコードを足したら、`apps/app/lib/mock_server/` の中に置いたか。定数は呼び出し側に埋め込まれるので、`check:debug_tree_shaking` では検出できない（[docs/MOCK_SERVER.md のアプリへの組み込み](../../../../docs/MOCK_SERVER.md#アプリへの組み込み)）。
- `marionette_mcp` か `marionette_flutter` のバージョンを変えたら、[docs/SETUP_MCP_SERVER.md のセットアップ](../../../../docs/SETUP_MCP_SERVER.md#セットアップ)のとおり、パッチまで同じバージョンにしたか。違うと接続できないが、CI はバージョンの一致を確かめない。
- `apps/app/flavor/` に値を足したら、dev、stg、prd の 3 つすべてに足したか。足し忘れても analyze とテストは通る。

## CI

- ジョブを足したとき、またはジョブの結果に関わるファイルを新しい場所や種類で足したときは、[docs/CI.md の実行するジョブを決める条件](../../../../docs/CI.md#実行するジョブを決める条件)を満たしているか（`wc-changes.yml` のフィルタ、`status-check` の `needs`、`check-pr.yaml` と `merge-queue.yaml` の両方）。フィルタから漏れたファイルだけを変えた PR では、ジョブがスキップされて検査されないまま通る。アプリの PR でも、Dart と YAML 以外のファイル（`packages/mock_server/assets/` など）を足すと当てはまる。
- ロックファイルを足したら、脆弱性の検査の 4 か所に足したか。`wc-check-vulnerabilities.yaml` のベースを取り出す `sparse-checkout` と `scan()` の `-L`（ベースにないうちは、あるときだけ渡す）、`issue-vulnerabilities.yaml` の `-L`、`wc-changes.yml` の `vulnerabilities` フィルタである。`sparse-checkout` だけに足すと、ヘッドのファイルが検査されないまま CI が通る。
- `mise.toml` の `[env]`、`[hooks]`、`[tool_alias]`、`[settings]` を変えたり、実行ファイルを足したりしたら、コードの変更として確かめたか。CI はこれらを PR のコードとして実行し、検査を壊すつもりの変更は防げない（[docs/CI.md の PR のコードを実行するジョブ](../../../../docs/CI.md#pr-のコードを実行するジョブ)）。

## テンプレートの設定

- 残るファイルから、テンプレートから作ったリポジトリで消えるファイル（`removal_list_on_use_template.txt`）へ相対リンクを足していないか。消えたあとに切れるリンクを、CI は検査しない。テンプレートから作ったリポジトリでは、この項目は当てはまらない。

## この一覧の直し方

- 新しい種類の見落としを見つけた人が Issue にし、別の PR で足す。
- 項目には、当てはまる条件、CI が検出しない理由、出典を書く。文書に書かれていることは、文書へのリンクにして書き写さない。
- CI で検出できるようになった項目は消す。
