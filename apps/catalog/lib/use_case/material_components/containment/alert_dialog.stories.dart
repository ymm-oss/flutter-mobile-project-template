import 'dart:async';

import 'package:flutter/material.dart';
import 'package:widgetbook/widgetbook.dart';

part 'alert_dialog.stories.g.dart';

const component = ComponentMeta(
  name: 'AlertDialog',
  path: '[Theme Preview]/Containment',
);

const meta = Meta(AlertDialogPreview.new);
const adaptiveMeta = Meta(AlertDialogPreview.adaptive);

final $Default = _Story();
final $Adaptive = _AdaptiveStory();

/// AlertDialog
/// https://api.flutter.dev/flutter/material/AlertDialog-class.html
class AlertDialogPreview extends StatelessWidget {
  const new({super.key}) : _builder = _alertDialog;
  const new adaptive({super.key}) : _builder = _adaptiveAlertDialog;

  final WidgetBuilder _builder;

  @override
  Widget build(BuildContext context) => _builder(context);
}

Widget _alertDialog(BuildContext context) => Scaffold(
  body: Center(
    child: ElevatedButton(
      onPressed: () {
        unawaited(
          showDialog<void>(
            useRootNavigator: false,
            context: context,
            builder: (context) {
              return AlertDialog(
                title: const Text('AlertDialog Title'),
                content: const SingleChildScrollView(
                  child: ListBody(
                    children: <Widget>[
                      Text('This is a demo alert dialog.'),
                    ],
                  ),
                ),
                actions: <Widget>[
                  TextButton(
                    child: const Text('Cancel'),
                    onPressed: () {
                      Navigator.of(context).pop();
                    },
                  ),
                  TextButton(
                    child: const Text('OK'),
                    onPressed: () {
                      Navigator.of(context).pop();
                    },
                  ),
                ],
              );
            },
          ),
        );
      },
      child: const Text('Show Default Dialog'),
    ),
  ),
);

Widget _adaptiveAlertDialog(BuildContext context) => Scaffold(
  body: Center(
    child: ElevatedButton(
      onPressed: () {
        unawaited(
          showDialog<void>(
            useRootNavigator: false,
            context: context,
            builder: (context) {
              return AlertDialog.adaptive(
                title: const Text('AlertDialog Title'),
                content: const Text(
                  'AlertDialog description',
                ),
                actions: <Widget>[
                  TextButton(
                    child: const Text('Cancel'),
                    onPressed: () {
                      Navigator.of(context).pop();
                    },
                  ),
                  TextButton(
                    child: const Text('OK'),
                    onPressed: () {
                      Navigator.of(context).pop();
                    },
                  ),
                ],
              );
            },
          ),
        );
      },
      child: const Text('Show Adaptive Dialog'),
    ),
  ),
);
