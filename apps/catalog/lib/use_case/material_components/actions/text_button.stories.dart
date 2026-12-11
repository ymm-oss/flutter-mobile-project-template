import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'text_button.stories.g.dart';

const component = ComponentMeta(
  name: 'TextButton',
  path: '[Theme Preview]/Actions/Common',
);

const meta = Meta(TextButtonPreview.new);

final $TextButton = _Story();

/// Common Buttons
/// https://api.flutter.dev/flutter/material/ButtonStyle-class.html
class TextButtonPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _textButton(context);
}

Widget _textButton(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      TextButton(
        onPressed: () {},
        child: const Text('Text'),
      ),
      const SizedBox(height: 16),
      const TextButton(
        onPressed: null,
        child: Text('Text'),
      ),
    ],
  ),
);
