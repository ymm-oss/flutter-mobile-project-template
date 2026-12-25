import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:internal_debug/ui.dart';
import 'package:material_ui/material_ui.dart';
import 'package:talker_flutter/talker_flutter.dart';

void main() {
  Future<void> pumpTalkerPage(WidgetTester tester) async {
    tester.view
      ..physicalSize = const Size(1200, 2400)
      ..devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      SystemChannels.platform,
      (_) async => null,
    );

    final talker = Talker(settings: TalkerSettings(useConsoleLogs: false))
      ..info('hello');
    await tester.pumpWidget(
      ProviderScope(
        overrides: [talkerProvider.overrideWithValue(talker)],
        child: MaterialApp(
          builder: (_, child) => TalkerCompatibilityBridge(child: child!),
          home: const TalkerPage(),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  group('TalkerPage', () {
    testWidgets('モニターを開ける', (tester) async {
      await pumpTalkerPage(tester);
      await tester.tap(find.byIcon(Icons.monitor_heart_outlined));
      await tester.pumpAndSettle();
      expect(find.text('Talker Monitor'), findsOneWidget);
    });

    testWidgets('設定を開ける', (tester) async {
      await pumpTalkerPage(tester);
      await tester.tap(find.byIcon(Icons.settings_rounded));
      await tester.pumpAndSettle();
      expect(find.text('Talker settings'), findsOneWidget);
    });

    testWidgets('ログをコピーすると SnackBar が出る', (tester) async {
      await pumpTalkerPage(tester);
      await tester.tap(find.byIcon(Icons.copy).first);
      await tester.pumpAndSettle();
      expect(find.text('Log item is copied in clipboard'), findsOneWidget);
    });
  });
}
