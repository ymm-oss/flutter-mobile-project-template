import 'package:catalog/components.g.dart';
import 'package:flutter/material.dart' hide ThemeMode;
import 'package:internal_design_theme/themes.dart';
import 'package:widgetbook/widgetbook.dart';

void main() {
  runApplication();
}

/// UI Catalog を起動する。
///
/// Binding は呼び出し元のエントリーポイントで初期化する。
void runApplication() {
  // catalog は Riverpod を使わないため ProviderScope は不要
  // ignore: riverpod_lint/missing_provider_scope
  runWidgetbook(config);
}

/// UI Catalog の設定。
final config = Config(
  components: components,
  // Widgetbook は material_ui を使うが、テンプレートは package:flutter/material.dart
  // を使っているため、flutter の MaterialApp で囲む
  appBuilder: (context, child) => MaterialApp(
    debugShowCheckedModeBanner: false,
    home: Material(child: child),
  ),
  // 下のAddonから順番にStoryを囲んでいく仕様になっている
  // 例えば、SafeAreaはViewportの中に表示される
  addons: [
    ThemeAddon<ThemeData>(
      {
        'Light': lightTheme(),
        'Dark': darkTheme(),
      },
      (context, theme, child) => Theme(
        data: theme,
        child: ColoredBox(
          color: theme.scaffoldBackgroundColor,
          child: DefaultTextStyle(
            style: theme.textTheme.bodyMedium!,
            child: child,
          ),
        ),
      ),
    ),
    _ViewportAddon(
      [
        IosViewports.iPhoneSE,
        IosViewports.iPhone13,
        IosViewports.iPad,
        AndroidViewports.samsungGalaxyA50,
        AndroidViewports.largeTablet,
      ],
    ),
    LocaleAddon(
      [
        const Locale('en', 'US'),
        const Locale('ja', 'JP'),
      ],
      [
        DefaultWidgetsLocalizations.delegate,
        DefaultMaterialLocalizations.delegate,
      ],
    ),
    BuilderAddon(
      name: 'Scaffold',
      builder: (context, child) {
        // 再帰的にScaffoldの有無を確認する関数
        bool searchScaffold(Element element, int depth) {
          // 現在のWidgetbookは最上位近くにScaffoldがあるため、それを除外するためにdepthを比較している
          final hasScaffold = depth > 1 && element.widget is Scaffold;
          if (hasScaffold) {
            return true;
          }

          var hasScaffoldInChildren = false;
          // 子要素を走査
          element.visitChildren((child) {
            if (!hasScaffoldInChildren) {
              hasScaffoldInChildren = searchScaffold(child, depth + 1);
            }
          });

          return hasScaffoldInChildren;
        }

        // 走査開始
        final element = context as Element;
        final hasScaffold = searchScaffold(element, 0);

        return hasScaffold
            ? child
            : Scaffold(
                body: child,
              );
      },
    ),
    BuilderAddon(
      name: 'SafeArea',
      builder: (context, child) => SafeArea(child: child),
    ),
    AlignmentAddon(),
    TextScaleAddon(),
  ],
);

/// 選んだ端末の platform を、package:flutter/material.dart の Theme にも渡す
/// ViewportAddon。
///
/// ViewportAddon は platform を material_ui の Theme にだけ設定するため。
class _ViewportAddon extends ViewportAddon {
  new(super.viewports);

  @override
  Widget apply(BuildContext context, Widget child, ViewportData setting) {
    return super.apply(
      context,
      Builder(
        builder: (context) => Theme(
          data: Theme.of(context).copyWith(platform: setting.platform),
          child: child,
        ),
      ),
      setting,
    );
  }
}
