import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'outlined_button.stories.g.dart';

const component = ComponentMeta(
  name: 'OutlinedButton',
  path: '[Theme Preview]/Actions/Common',
);

const meta = Meta(OutlinedButtonPreview.new);

final $OutlinedButton = _Story();

/// Common Buttons
/// https://api.flutter.dev/flutter/material/ButtonStyle-class.html
class OutlinedButtonPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _outlinedButton(context);
}

Widget _outlinedButton(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      OutlinedButton(
        onPressed: () {},
        child: const Text('Outlined'),
      ),
      const SizedBox(height: 16),
      const OutlinedButton(
        onPressed: null,
        child: Text('Outlined'),
      ),
    ],
  ),
);
