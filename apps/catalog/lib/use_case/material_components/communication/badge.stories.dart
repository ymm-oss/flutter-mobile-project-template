import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'badge.stories.g.dart';

const component = ComponentMeta(
  name: 'Badge',
  path: '[Theme Preview]/Communication',
);

const meta = Meta(BadgePreview.new);

final $Badge = _Story();

/// Badge
/// https://api.flutter.dev/flutter/material/Badge-class.html
class BadgePreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _badge(context);
}

Widget _badge(BuildContext context) => Center(
  child: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      IconButton(
        onPressed: () {},
        icon: const Badge(
          child: Icon(Icons.notifications),
        ),
      ),
      const SizedBox(height: 16),
      IconButton(
        onPressed: () {},
        icon: const Badge(
          label: Text('3'),
          child: Icon(Icons.notifications),
        ),
      ),
      const SizedBox(height: 16),
      IconButton(
        onPressed: () {},
        icon: Badge.count(
          count: 99,
          child: const Icon(Icons.notifications),
        ),
      ),
      const SizedBox(height: 16),
      IconButton(
        onPressed: () {},
        icon: Badge(
          backgroundColor: Theme.of(context).colorScheme.error,
          label: const Text('NEW'),
          padding: const EdgeInsets.symmetric(horizontal: 8),
          child: const Icon(Icons.notifications),
        ),
      ),
      const SizedBox(height: 16),
      IconButton(
        onPressed: () {},
        icon: const Badge(
          isLabelVisible: false,
          child: Icon(Icons.notifications),
        ),
      ),
    ],
  ),
);
