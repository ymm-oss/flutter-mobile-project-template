# このリポジトリで確かめること

差分で変わったコードの場所に当てはまる節を読み、その観点で差分を見る。観点の根拠はリンク先の文書と既存の実装である。文書とこの一覧が食い違うときは、文書に従う。

CI、husky のフック、linter（yumemi_lints、riverpod_lint）が検出するもの（format、lint、テスト、スペル、生成コードの差分、パッケージの循環参照など）は書かない。

## Presentation（`apps/app/lib/presentation/`、`apps/app/lib/router/`）

- ビジネスロジックを Widget や Notifier に直接書いていないか。ドメインのルールは `domain_model` か `domain_logic` に、複数の Repository を組み合わせる処理は UseCase に置く（[docs/ARCHITECTURE.md の Presentation Layer](../../../../docs/ARCHITECTURE.md#presentation-layer)）。単純な CRUD を Repository から直接呼ぶのは、文書が認めているので指摘しない
- UseCase と Repository を、`composition_root` の provider から取っているか。`application` や `infrastructure` のクラスを直接 import していないか（`AGENTS.md` の「レイヤーと置き場所」）
- Notifier で `await` のあとに `state` を変える前に、`ref.mounted` を確かめているか（[docs/ARCHITECTURE.md の実装例](../../../../docs/ARCHITECTURE.md#presentation-layer)）
- 画面の文言を直書きせず、`packages/design_ui/res/i18n/` の定義から取っているか。ja と en の両方に足したか
- 画面を足したら、`apps/app/lib/router/routes/` の既存のルートと同じく `@TypedGoRoute` で定義しているか

## Application（`packages/application/`）

- 1 つの UseCase が 1 つの操作だけを扱っているか（[docs/ARCHITECTURE.md の Application Layer](../../../../docs/ARCHITECTURE.md#application-layer)）
- Repository の実装ではなく、`domain_logic` のインターフェースに依存しているか
- 下の層から来た例外を、プロジェクトのエラーハンドリングの方針どおりに扱っているか（[docs/ARCHITECTURE.md のエラーハンドリングの方針](../../../../docs/ARCHITECTURE.md#エラーハンドリングの方針)）

## Infrastructure（`packages/infrastructure/`）

- 外部の API、保存先、端末の機能から受け取った形式を、ドメインモデルに変換してから返しているか。外部の型を上の層に漏らしていないか（[docs/ARCHITECTURE.md の Infrastructure Layer](../../../../docs/ARCHITECTURE.md#infrastructure-layer)）
- 外部の例外をエラーハンドリングの方針どおりに変換して投げているか
- `openapi/` の仕様書を変えたら、アプリに組み込むモックサーバーの応答も意図どおりか（[docs/MOCK_SERVER.md](../../../../docs/MOCK_SERVER.md)）

## Domain（`packages/domain_model/`、`packages/domain_logic/`）

- エンティティと値オブジェクトをイミュータブルにしているか。状態の変更を、新しいインスタンスを返す形にしているか（[docs/MODELING.md のイミュータブル（不変）設計](../../../../docs/MODELING.md#イミュータブル不変設計)）
- 識別子を持つべきものをエンティティに、属性だけで決まるものを値オブジェクトにしているか（[docs/MODELING.md の値オブジェクトと集約ルート/エンティティの区別](../../../../docs/MODELING.md#値オブジェクトと集約ルートエンティティの区別)）
- そのモデルに関するルール（比較、判定、検証）を、モデルの外の UseCase や画面に書いていないか（[docs/MODELING.md のドメインロジックの内包](../../../../docs/MODELING.md#ドメインロジックの内包リッチドメインモデル)）
- 集約を足したり変えたりしたら、[docs/MODELING.md](../../../../docs/MODELING.md) の「各領域（集約）ごとのクラス設計」も直したか

## Design（`packages/design_theme/`、`packages/design_ui/`、`apps/catalog/`）

- 色、文字の大きさ、余白を直書きせず、`design_theme` のテーマから取っているか
- ほかの画面でも使う部品を、`apps/app` ではなく `design_ui` に置いているか（[docs/ARCHITECTURE.md の Design Layer](../../../../docs/ARCHITECTURE.md#design-layer)）
- `design_ui` に部品を足したり見た目を変えたりしたら、`apps/catalog/lib/use_case/` にその状態を確かめられる UseCase があるか

## 依存の構成と起動時の設定（`apps/app/lib/composition_root/`、`apps/app/lib/configuration/`、`apps/app/flavor/`）

- 新しい Repository や UseCase の provider を `composition_root` に置き、実装の選択をそこだけで行っているか（[docs/ARCHITECTURE.md の Composition Root パターン](../../../../docs/ARCHITECTURE.md#composition-root-パターン)）
- flavor ごとの値を足したら、`apps/app/flavor/` の dev、stg、prd の 3 つすべてに足し、`build_config.dart` で読んでいるか

## パッケージの依存（各パッケージの `pubspec.yaml`）

- 足した依存の向きが [docs/ARCHITECTURE.md](../../../../docs/ARCHITECTURE.md#レイヤーパッケージ構造) の図と合っているか
- デバッグ用、開発用のパッケージをアプリの依存に足したら、`scripts/check-debug-tree-shaking.sh` の `forbidden_libraries` に足したか。書かれていないパッケージは、release ビルドに入っても CI が検出しない（#782）

## CI とテンプレートの設定

アプリのコード以外を変える PR では、次も確かめる。どれも、漏れても CI、husky のフック、linter は検出しない。

- ジョブの結果に関わるファイルが、`.github/workflows/wc-changes.yml` のそのジョブのフィルタに入っているか。足したジョブが `status-check` の `needs` に入っているか。`check-pr.yaml` と `merge-queue.yaml` の両方を変えたか（[docs/CI.md](../../../../docs/CI.md)）
- ロックファイルを足したら、脆弱性の検査の 3 か所（`wc-check-vulnerabilities.yaml`、`issue-vulnerabilities.yaml`、`wc-changes.yml` の `vulnerabilities`）に足したか
- テンプレートから作ったリポジトリで消えるファイル（`removal_list_on_use_template.txt`）へ、残るファイルから相対リンクしていないか

## この一覧の直し方

- 新しい種類の見落としを見つけた人が Issue にし、別の PR で足す。
- 文書や仕組みを変える PR で、その観点も直す。CI、husky のフック、linter で検出できるようになった観点は消す。
