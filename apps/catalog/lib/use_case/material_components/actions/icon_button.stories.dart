import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'icon_button.stories.g.dart';

const component = ComponentMeta(
  name: 'IconButton',
  path: '[Theme Preview]/Actions',
);

const meta = Meta(IconButtonPreview.new);
const filledMeta = Meta(IconButtonPreview.filled);
const tonalMeta = Meta(IconButtonPreview.tonal);
const outlinedMeta = Meta(IconButtonPreview.outlined);

final $Default = _Story();
final $Filled = _FilledStory();
final $Tonal = _TonalStory();
final $Outlined = _OutlinedStory();

/// IconButton
/// https://api.flutter.dev/flutter/material/IconButton-class.html
class IconButtonPreview extends StatelessWidget {
  const new({super.key}) : _builder = _iconButton;
  const new filled({super.key}) : _builder = _filledIconButton;
  const new tonal({super.key}) : _builder = _filledTonalIconButton;
  const new outlined({super.key}) : _builder = _outlinedIconButton;

  final WidgetBuilder _builder;

  @override
  Widget build(BuildContext context) => _builder(context);
}

Widget _iconButton(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      IconButton(
        onPressed: () {},
        icon: const Icon(Icons.settings),
      ),
      const SizedBox(height: 16),
      const IconButton(
        onPressed: null,
        icon: Icon(Icons.settings),
      ),
    ],
  ),
);

Widget _filledIconButton(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      IconButton.filled(
        onPressed: () {},
        icon: const Icon(Icons.settings),
      ),
      const SizedBox(height: 16),
      const IconButton.filled(
        onPressed: null,
        icon: Icon(Icons.settings),
      ),
    ],
  ),
);

Widget _filledTonalIconButton(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      IconButton.filledTonal(
        onPressed: () {},
        icon: const Icon(Icons.settings),
      ),
      const SizedBox(height: 16),
      const IconButton.filledTonal(
        onPressed: null,
        icon: Icon(Icons.settings),
      ),
    ],
  ),
);

Widget _outlinedIconButton(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      IconButton.outlined(
        onPressed: () {},
        icon: const Icon(Icons.settings),
      ),
      const SizedBox(height: 16),
      const IconButton.outlined(
        onPressed: null,
        icon: Icon(Icons.settings),
      ),
    ],
  ),
);
