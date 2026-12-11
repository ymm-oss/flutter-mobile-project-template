import 'package:catalog/use_case/material_components/navigation/navigation_drawer.stories.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import '../test_app.dart';

void main() {
  goldenTestsGroup(
    componentName: 'NavigationDrawer',
    pumpWidget: (tester, widget) async {
      await tester.pumpWidget(widget);
      final button = find.byType(ElevatedButton);
      button.evaluate();
      for (var i = 0; i < button.found.length; i++) {
        await tester.tap(button.at(i));
      }
      await tester.pumpAndSettle();
    },
    testScenarios: [
      const TestScenario(
        child: NavigationDrawerPreview(),
      ),
    ],
  );
}
