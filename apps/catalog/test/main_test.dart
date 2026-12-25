import 'package:catalog/main.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

void main() {
  group('Viewport の Addon', () {
    final addon = config.addons!.whereType<ViewportAddon>().single;

    Future<TargetPlatform> pumpStory(
      WidgetTester tester,
      ViewportData viewport,
    ) async {
      late TargetPlatform platform;
      await tester.pumpWidget(
        MaterialApp(
          // どの端末とも違う platform にして、端末の platform に変わるかを見る
          theme: ThemeData(platform: TargetPlatform.macOS),
          home: Builder(
            builder: (context) => addon.apply(
              context,
              Builder(
                builder: (context) {
                  platform = Theme.of(context).platform;
                  return const SizedBox();
                },
              ),
              viewport,
            ),
          ),
        ),
      );
      return platform;
    }

    testWidgets('iOS の端末を選ぶと、ストーリーの platform が iOS になる', (tester) async {
      expect(
        await pumpStory(tester, IosViewports.iPhone13),
        TargetPlatform.iOS,
      );
    });

    testWidgets('Android の端末を選ぶと、ストーリーの platform が Android になる', (
      tester,
    ) async {
      expect(
        await pumpStory(tester, AndroidViewports.samsungGalaxyA50),
        TargetPlatform.android,
      );
    });
  });
}
