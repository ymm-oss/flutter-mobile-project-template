import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'time_picker.stories.g.dart';

const component = ComponentMeta(
  name: 'TimePickerDialog',
  path: '[Theme Preview]/Selection',
);

const meta = Meta(TimePickerDialogPreview.new);

final $TimePicker = _Story();

/// TimePicker
/// https://api.flutter.dev/flutter/material/showTimePicker.html
class TimePickerDialogPreview extends StatelessWidget {
  const new({super.key, this.portrait = true});

  /// true なら縦向き、false なら横向きで表示する。
  final bool portrait;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: ElevatedButton(
          onPressed: () async {
            final result = await showTimePicker(
              useRootNavigator: false,
              context: context,
              initialTime: TimeOfDay.now(),
              orientation: portrait
                  ? Orientation.portrait
                  : Orientation.landscape,
            );
            if (context.mounted) {
              ScaffoldMessenger.maybeOf(context)?.showSnackBar(
                SnackBar(content: Text('Result: ${result?.format(context)}')),
              );
            }
          },
          child: const Text('Show TimePicker'),
        ),
      ),
    );
  }

  @override
  void debugFillProperties(DiagnosticPropertiesBuilder properties) {
    super.debugFillProperties(properties);
    properties.add(DiagnosticsProperty<bool>('portrait', portrait));
  }
}
