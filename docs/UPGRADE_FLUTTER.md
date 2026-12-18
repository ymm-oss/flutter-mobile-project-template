---
doc_link_id: dl-79gra9
---

### 手順 <!-- dl-5vvgky -->

1. `mise use flutter@<upgrade version>` を実行
   - 例: `mise use flutter@3.29.3`
   - `mise.toml` と一緒に `mise.lock` も更新されるので、両方をコミットする
2. `mise use -g flutter@<upgrade version>` を実行
3. VS Code を使っている場合は、ウィンドウをリロードする
   - mise-vscode が `.vscode/mise-tools/flutter` を新しい SDK に張り替え、リロード後に Dart 拡張がその SDK を読み込む
4. ルートの `pubspec.yaml` の `sdk` バージョンを更新
5. ルートの `pubspec.yaml` の `melos` > `command` > `bootstrap` > `environment` にある `sdk`, `flutter` のバージョンを更新

```yaml
melos:
  command:
    bootstrap:
      environment:
        sdk: ^x.x.x
        flutter: ^x.x.x
```

> [!NOTE]
> `analysis_options.yaml`でyumemi_lintsのルールバージョンの更新が必要です。手順 8 の`dart run melos run update:yumemi_lints --no-select`と`(cd tools/layer_lint && dart run yumemi_lints update)`で、ルート・`yumemi_lints`を依存に直接書いたパッケージ（今は`samples/webview`）・ワークスペース外の`tools/layer_lint`の`analysis_options.yaml`が更新されます。更新を忘れると、CI の diff-gen が失敗します。
>
> ```yaml
> include: package:yumemi_lints/flutter/x.x.x/recommended.yaml
> ```
>
> ただしyumemi_lints自体のバージョンが古くて最新Flutterバージョンに対応していない場合があるので、その場合はyumemi_lintsを更新してください。対応していない場合も`update:yumemi_lints`はエラーにならず、対応している最新のバージョンを書きます。

6. `tools/layer_lint/pubspec.yaml`（ワークスペース外の独立パッケージ）の `environment.sdk` と、完全なバージョン固定にしている `analysis_server_plugin`、`analyzer`、`analyzer_testing` が新しい Dart SDK に対応しているか確認し、必要に応じて更新する
   - analyzer plugin は `pubspec.lock` を無視して解決されるため、互換性のないバージョンのままだとプラグインが動作しなくなる
   - `riverpod_lint` と `layer_lint` の依存は一緒に解決されるため、`analyzer` と `analysis_server_plugin` は、ルートの `analysis_options.yaml` で固定した `riverpod_lint` の `pubspec.yaml` の制約も満たすバージョンにする。満たせないときは `riverpod_lint` も更新する
7. `mise run bootstrap` を実行し、ルートと `tools/layer_lint` の `pubspec.lock` を更新して、両方をコミットする
8. `dart run melos run update:yumemi_lints --no-select` と `(cd tools/layer_lint && dart run yumemi_lints update)` を実行する
   - 変わった `analysis_options.yaml` をコミットする
9. `mise run check:layer_lint` を実行し、`layer_lint` プラグインが新しい SDK でも無効化されずに動作することを確認
   - プラグインの対応が間に合わず analyze が止まるときは、一時的にルートの `analysis_options.yaml` の `plugins` から `layer_lint` を外してよい（`layers.yaml` は残したままでよい）。外している間はレイヤーの検査が止まり、`check:layer_lint`（CI の check-pr と merge queue でも実行する）が失敗するので、CI のそのステップも一時的に外す。対応できたら両方を戻す
10. iOS でアプリが起動できることを確認
11. Android でアプリが起動できることを確認
12. [Migration Guide](https://docs.flutter.dev/release/breaking-changes) に従い、必要に応じて deprecate 箇所を修正

### 注意ポイント <!-- dl-j6gqya -->

- iOS Simulator や Android Emulator だけでなく、実機も動作することを確認
- Flutter 側だけでなく、 Android・iOS 側で利用しているパッケージ・プラグイン・ライブラリの更新が必要ないか確認
