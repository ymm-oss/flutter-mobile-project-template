import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'snack_bar.stories.g.dart';

const component = ComponentMeta(
  name: 'SnackBar',
  path: '[Theme Preview]/Communication',
);

const meta = Meta(SnackBarPreview.new);

final $SnackBar = _Story();

/// SnackBar
/// https://api.flutter.dev/flutter/material/SnackBar-class.html
class SnackBarPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _snackBar(context);
}

Widget _snackBar(BuildContext context) => Scaffold(
  body: Center(
    child: ElevatedButton(
      onPressed: () {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: const Text('This is a snackbar'),
            action: SnackBarAction(
              label: 'Action',
              onPressed: () {},
            ),
          ),
        );
      },
      child: const Text('Show SnackBar'),
    ),
  ),
);
