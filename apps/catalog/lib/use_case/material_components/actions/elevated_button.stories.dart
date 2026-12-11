import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'elevated_button.stories.g.dart';

const component = ComponentMeta(
  name: 'ElevatedButton',
  path: '[Theme Preview]/Actions/Common',
);

const meta = Meta(ElevatedButtonPreview.new);

final $ElevatedButton = _Story();

/// Common Buttons
/// https://api.flutter.dev/flutter/material/ButtonStyle-class.html
class ElevatedButtonPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _elevatedButton(context);
}

Widget _elevatedButton(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      ElevatedButton(
        onPressed: () {},
        child: const Text('Elevated'),
      ),
      const SizedBox(height: 16),
      const ElevatedButton(
        onPressed: null,
        child: Text('Elevated'),
      ),
    ],
  ),
);
