import 'package:catalog/use_case/material_components/selection/slider.stories.dart';

import '../test_app.dart';

void main() {
  goldenTestsGroup(
    componentName: 'Slider',
    testScenarios: [
      const TestScenario(
        child: SliderPreview(),
      ),
    ],
  );
}
