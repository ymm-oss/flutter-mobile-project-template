import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'linear_progress_indicator.stories.g.dart';

const component = ComponentMeta(
  name: 'LinearProgressIndicator',
  path: '[Theme Preview]/Communication/ProgressIndicator',
);

const meta = Meta(LinearProgressIndicatorPreview.new);

final $LinearProgressIndicator = _Story();

/// LinearProgressIndicator
/// https://api.flutter.dev/flutter/material/LinearProgressIndicator-class.html
class LinearProgressIndicatorPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _linearProgressIndicator(context);
}

Widget _linearProgressIndicator(BuildContext context) =>
    const LinearProgressIndicator();
