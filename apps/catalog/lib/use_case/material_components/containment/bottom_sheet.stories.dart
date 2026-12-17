import 'dart:async';

import 'package:flutter/material.dart';
import 'package:widgetbook/widgetbook.dart';

part 'bottom_sheet.stories.g.dart';

const component = ComponentMeta(
  name: 'BottomSheet',
  path: '[Theme Preview]/Containment',
);

const meta = Meta(BottomSheetPreview.new);

final $BottomSheet = _Story();

/// BottomSheet
/// https://api.flutter.dev/flutter/material/BottomSheet-class.html
class BottomSheetPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _bottomSheet(context);
}

Widget _bottomSheet(BuildContext context) => Scaffold(
  body: Center(
    child: ElevatedButton(
      onPressed: () {
        unawaited(
          showModalBottomSheet<void>(
            context: context,
            builder: (context) {
              return SizedBox(
                height: 200,
                child: Center(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    mainAxisSize: MainAxisSize.min,
                    children: <Widget>[
                      const Text('Modal BottomSheet'),
                      ElevatedButton(
                        child: const Text('Close BottomSheet'),
                        onPressed: () => Navigator.pop(context),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
        );
      },
      child: const Text('Show BottomSheet'),
    ),
  ),
);
