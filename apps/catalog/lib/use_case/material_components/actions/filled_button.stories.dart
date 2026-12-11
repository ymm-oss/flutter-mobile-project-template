import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'filled_button.stories.g.dart';

const component = ComponentMeta(
  name: 'FilledButton',
  path: '[Theme Preview]/Actions/Common',
);

const meta = Meta(FilledButtonPreview.new);
const tonalMeta = Meta(FilledButtonPreview.tonal);

final $Default = _Story();
final $Tonal = _TonalStory();

/// Common Buttons
/// https://api.flutter.dev/flutter/material/ButtonStyle-class.html
class FilledButtonPreview extends StatelessWidget {
  const new({super.key}) : _builder = _filledButton;
  const new tonal({super.key}) : _builder = _filledTonalButton;

  final WidgetBuilder _builder;

  @override
  Widget build(BuildContext context) => _builder(context);
}

Widget _filledButton(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      FilledButton(
        onPressed: () {},
        child: const Text('Filled'),
      ),
      const SizedBox(height: 16),
      const FilledButton(
        onPressed: null,
        child: Text('Filled'),
      ),
    ],
  ),
);

Widget _filledTonalButton(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      FilledButton.tonal(
        onPressed: () {},
        child: const Text('Filled Tonal'),
      ),
      const SizedBox(height: 16),
      const FilledButton.tonal(
        onPressed: null,
        child: Text('Filled Tonal'),
      ),
    ],
  ),
);
