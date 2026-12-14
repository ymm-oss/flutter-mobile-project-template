---
title: "[初期セットアップ] アイコンの設定"
labels: initialization
---

## アイコンについて

### iOS

- iOSのアイコンの場合、Apple Storeで使用されている画像サイズは1024x1024で、それ以外のサイズの場合は[flutter_launcher_icons]が自動的に小さいものを生成します。
- アイコンのサイズは1024x1024以下でも問題ありませんが、小さすぎると画質が悪いアイコンになる可能性があります。

### Android

- Adaptive Launcher IconsはAndroid 8.0（APIレベル26）で導入され、デバイスの種類ごとに異なる形で表示できるようになりました。
  - `adaptive_icon_foreground`
    - ロゴまたはアイコン画像
    - 画像のサイズは1024x1024。
    - ロゴは画像の中央に置き、画像の幅の0.61倍（108dpのうち66dp）を直径とする円に収まる範囲で、なるべく大きくする。円からはみ出た部分は、端末のマスクで切れることがある。
    - `apps/app/flutter_launcher_icons-*.yaml`で`adaptive_icon_foreground_inset`を`0`にしているため、[flutter_launcher_icons]は画像に余白を足さない。余白は画像の中で取る。
    - `adaptive_icon_monochrome`を足す場合も、同じ`adaptive_icon_foreground_inset`の値が使われる。monochromeの画像も、余白は画像の中で取る。

  - `adaptive_icon_background`
    - アイコンの背景画像
    - カラーコードまたは背景画像が必須。
    - 画像のサイズは1024x1024。

- 以下の表には、特定のアイコンが含まれています。画像には枠線がありますが、視認性のためにつけているだけで、アイコンを追加する際には枠線は必要ありません。
- 詳しい説明は[adaptive icon guide]を確認してください。

|                                                        `adaptive_icon_foreground`                                                         |                                                        `adaptive_icon_background`                                                         |
| :---------------------------------------------------------------------------------------------------------------------------------------: | :---------------------------------------------------------------------------------------------------------------------------------------: |
| <img src="https://github.com/ymm-oss/flutter-mobile-project-template/assets/67954894/0d1e1559-1600-4c12-aea6-2b4b234c7f41" width="300" /> | <img src="https://github.com/ymm-oss/flutter-mobile-project-template/assets/67954894/521be3f1-945c-4c08-9c81-6f612679801c" width="300" /> |

## アイコンの生成

[flutter_launcher_icons]はワークスペースの依存に含めていません。ワークスペースの外にある`tools/launcher_icons/`から実行します。間接依存のバージョンも、`tools/launcher_icons/pubspec.lock`で固定しています。

1. `apps/app/assets/launcher_icon/`にある環境ごとの画像を差し替えます。ファイル名を変えるときは、`apps/app/flutter_launcher_icons-*.yaml`の`image_path`と`adaptive_icon_foreground`も直します。
2. リポジトリのルートで、次のコマンドを実行します。`apps/app/flutter_launcher_icons-*.yaml`ごとに、各環境のアイコンが生成されます。

   ```shell
   mise run gen:launcher_icons
   ```

3. 生成された次のファイルをコミットします。`<環境>`は`dev`、`stg`、`prd`です。
   - Android: `apps/app/android/app/src/<環境>/res/`
   - iOS: `apps/app/ios/Runner/Assets.xcassets/AppIcon-<環境>.appiconset/`

<!-- Links -->

[flutter_launcher_icons]: https://pub.dev/packages/flutter_launcher_icons
[adaptive icon guide]: https://developer.android.com/guide/practices/ui_guidelines/icon_design_adaptive?hl=ja
