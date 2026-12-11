import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'floating_action_button.stories.g.dart';

const component = ComponentMeta(
  name: 'FloatingActionButton',
  path: '[Theme Preview]/Actions',
);

const meta = Meta(FloatingActionButtonPreview.new);

final $FloatingActionButton = _Story();

/// FloatingActionButton
/// https://api.flutter.dev/flutter/material/FloatingActionButton-class.html
class FloatingActionButtonPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _floatingActionButton(context);
}

Widget _floatingActionButton(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      FloatingActionButton.small(
        onPressed: () {},
        child: const Icon(Icons.add),
      ),
      const SizedBox(height: 16),
      FloatingActionButton(
        onPressed: () {},
        child: const Icon(Icons.add),
      ),
      const SizedBox(height: 16),
      FloatingActionButton.large(
        onPressed: () {},
        child: const Icon(Icons.add),
      ),
      const SizedBox(height: 16),
      FloatingActionButton.extended(
        onPressed: () {},
        icon: const Icon(Icons.add),
        label: const Text('Create'),
      ),
      const SizedBox(height: 16),
      const FloatingActionButton(
        onPressed: null,
        child: Icon(Icons.add),
      ),
    ],
  ),
);
