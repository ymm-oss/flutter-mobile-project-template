import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'menu.stories.g.dart';

const component = ComponentMeta(
  name: 'MenuAnchor',
  path: '[Theme Preview]/Selection',
);

const meta = Meta(MenuAnchorPreview.new);

final $Menu = _Story();

/// Menu
/// https://api.flutter.dev/flutter/material/MenuAnchor-class.html
class MenuAnchorPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _menu(context);
}

Widget _menu(BuildContext context) {
  final buttonFocusNode = FocusNode(debugLabel: 'Menu Button');

  return Scaffold(
    appBar: AppBar(
      title: const Text('MenuAnchor Simple Example'),
      actions: <Widget>[
        MenuAnchor(
          menuChildren: [
            MenuItemButton(
              onPressed: () {},
              child: const Text('Revert'),
            ),
            MenuItemButton(
              onPressed: () {},
              child: const Text('Setting'),
            ),
            MenuItemButton(
              onPressed: () {},
              child: const Text('Send Feedback'),
            ),
          ],
          builder: (_, controller, child) {
            return IconButton(
              focusNode: buttonFocusNode,
              onPressed: () {
                if (controller.isOpen) {
                  controller.close();
                } else {
                  controller.open();
                }
              },
              icon: const Icon(Icons.more_vert),
            );
          },
        ),
      ],
    ),
  );
}
