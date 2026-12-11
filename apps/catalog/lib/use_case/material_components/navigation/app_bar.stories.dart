import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'app_bar.stories.g.dart';

const component = ComponentMeta(
  name: 'AppBar',
  path: '[Theme Preview]/Navigation',
);

const meta = Meta(AppBarPreview.new);

final $Default = _Story();

/// AppBar
/// https://api.flutter.dev/flutter/material/AppBar-class.html
class AppBarPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _appBar(context);
}

Widget _appBar(BuildContext context) => Scaffold(
  appBar: AppBar(
    title: const Text('AppBar Sample'),
    actions: <Widget>[
      IconButton(
        icon: const Icon(Icons.add_alert),
        tooltip: 'Show Snackbar',
        onPressed: () {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('This is a snackbar')),
          );
        },
      ),
    ],
  ),
  body: ListView.builder(
    itemCount: 100,
    itemBuilder: (context, index) => ListTile(
      title: const Text('Title'),
      subtitle: const Text('Subtitle'),
      onTap: () {},
    ),
  ),
);
