import 'package:catalog/use_case/material_components/selection/radio.stories.dart';

import '../test_app.dart';

void main() {
  goldenTestsGroup(
    componentName: 'Radio',
    testScenarios: [
      const TestScenario(
        child: RadioPreview(),
      ),
    ],
  );
}
