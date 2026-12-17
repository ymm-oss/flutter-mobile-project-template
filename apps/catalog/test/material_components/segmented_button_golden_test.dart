import 'package:catalog/use_case/material_components/actions/segmented_button.stories.dart';

import '../test_app.dart';

void main() {
  goldenTestsGroup(
    componentName: 'SegmentedButton',
    testScenarios: [
      const TestScenario(
        child: SegmentedButtonPreview(),
      ),
    ],
  );
}
