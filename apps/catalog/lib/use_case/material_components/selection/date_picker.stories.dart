import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'date_picker.stories.g.dart';

const component = ComponentMeta(
  name: 'DatePickerDialog',
  path: '[Theme Preview]/Selection',
);

const meta = Meta(DatePickerDialogPreview.new);

final $DatePicker = _Story();

/// DatePicker
/// https://api.flutter.dev/flutter/material/showDatePicker.html
class DatePickerDialogPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _datePicker(context);
}

Widget _datePicker(BuildContext context) {
  return Scaffold(
    body: Center(
      child: ElevatedButton(
        onPressed: () async {
          final first = DateTime.now();
          final last = first.add(const Duration(days: 6));
          final result = await showDatePicker(
            context: context,
            firstDate: first,
            lastDate: last,
            useRootNavigator: false,
          );
          if (context.mounted) {
            ScaffoldMessenger.maybeOf(
              context,
            )?.showSnackBar(SnackBar(content: Text('Result: $result')));
          }
        },
        child: const Text('Show DatePicker'),
      ),
    ),
  );
}
