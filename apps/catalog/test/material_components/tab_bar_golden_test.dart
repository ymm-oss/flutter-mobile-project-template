import 'package:catalog/use_case/material_components/navigation/tab_bar.stories.dart';

import '../test_app.dart';

void main() {
  goldenTestsGroup(
    componentName: 'TabBar',
    testScenarios: [
      const TestScenario(
        child: TabBarPreview(),
      ),
    ],
  );
}
