### 手順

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
> `analysis_options.yaml`でyumemi_lintsのルールバージョンの更新が必要です。ルートの`analysis_options.yaml`は手順 8 で手で更新します。yumemi_lintsを依存に直接書いたパッケージ（今は`samples/webview`）の`analysis_options.yaml`は、手順 9 の`dart run melos run update:yumemi_lints --no-select`で更新されます。CI の diff-gen が検査するのは後者だけで、ルートの`include:`が古くても失敗しません。
>
> ```yaml
> include: package:yumemi_lints/flutter/x.x.x/recommended.yaml
> ```
>
> ただしyumemi_lints自体のバージョンが古くて最新Flutterバージョンに対応していない場合があるので、その場合はyumemi_lintsを更新してください。

6. `tools/layer_lint/pubspec.yaml`（ワークスペース外の独立パッケージ）で完全なバージョン固定にしている `analysis_server_plugin`、`analyzer`、`analyzer_testing`（および `environment.sdk`）が、新しい Dart SDK に対応しているか確認し、必要に応じて更新する
   - analyzer plugin は `pubspec.lock` を無視して解決されるため、互換性のないバージョンのままだとプラグインが動作しなくなる
   - あわせて `tools/layer_lint/analysis_options.yaml` の `include:` の Dart バージョンも新しい SDK に合わせて更新する
7. `mise run bootstrap`（または `dart run melos bootstrap` と `(cd tools/layer_lint && dart pub get)`）を実行し、ルートと `tools/layer_lint/pubspec.lock` を更新する
8. ルートの`analysis_options.yaml`の`include:`にあるバージョンを、手順 5 で指定した`flutter`のバージョン（例: `3.47`）に合わせて更新
9. `dart run melos run update:yumemi_lints --no-select`コマンドを実行
10. `mise run check:layer_lint` を実行し、`layer_lint` プラグインが新しい SDK でも無効化されずに動作することを確認
11. iOS でアプリが起動できることを確認
12. Android でアプリが起動できることを確認
13. [Migration Guide](https://docs.flutter.dev/release/breaking-changes) に従い、必要に応じて deprecate 箇所を修正

### 注意ポイント

- iOS Simulator や Android Emulator だけでなく、実機も動作することを確認
- Flutter 側だけでなく、 Android・iOS 側で利用しているパッケージ・プラグイン・ライブラリの更新が必要ないか確認
