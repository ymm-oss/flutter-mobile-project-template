import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'circular_progress_indicator.stories.g.dart';

const component = ComponentMeta(
  name: 'CircularProgressIndicator',
  path: '[Theme Preview]/Communication/ProgressIndicator',
);

const meta = Meta(CircularProgressIndicatorPreview.new);
const adaptiveMeta = Meta(CircularProgressIndicatorPreview.adaptive);

final $CircularProgressIndicator = _Story();
final $CircularProgressIndicatorAdaptive = _AdaptiveStory();

/// CircularProgressIndicator
/// https://api.flutter.dev/flutter/material/CircularProgressIndicator-class.html
class CircularProgressIndicatorPreview extends StatelessWidget {
  const new({super.key}) : _builder = _circularProgressIndicator;
  const new adaptive({super.key})
    : _builder = _circularProgressIndicatorAdaptive;

  final WidgetBuilder _builder;

  @override
  Widget build(BuildContext context) => _builder(context);
}

Widget _circularProgressIndicator(BuildContext context) =>
    const CircularProgressIndicator();

/// TargetPlatform で表示が変わるサンプル
Widget _circularProgressIndicatorAdaptive(BuildContext context) =>
    const CircularProgressIndicator.adaptive();
