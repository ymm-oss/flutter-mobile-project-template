import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'divider.stories.g.dart';

const component = ComponentMeta(
  name: 'Divider',
  path: '[Theme Preview]/Containment',
);

const meta = Meta(DividerPreview.new);
const verticalMeta = Meta(DividerPreview.vertical);

final $Default = _Story();
final $Vertical = _VerticalStory();

/// Divider
/// https://api.flutter.dev/flutter/material/Divider-class.html
class DividerPreview extends StatelessWidget {
  const new({super.key}) : _builder = _divider;
  const new vertical({super.key}) : _builder = _verticalDivider;

  final WidgetBuilder _builder;

  @override
  Widget build(BuildContext context) => _builder(context);
}

Widget _divider(BuildContext context) => const Center(
  child: SizedBox(
    width: 300,
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text('Above'),
        Divider(),
        Text('Below'),
      ],
    ),
  ),
);

Widget _verticalDivider(BuildContext context) => const Center(
  child: SizedBox(
    height: 100,
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text('Left'),
        VerticalDivider(),
        Text('Right'),
      ],
    ),
  ),
);
