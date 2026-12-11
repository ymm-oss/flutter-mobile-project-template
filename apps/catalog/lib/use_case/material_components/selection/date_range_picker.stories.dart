import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'date_range_picker.stories.g.dart';

const component = ComponentMeta(
  name: 'DateRangePickerDialog',
  path: '[Theme Preview]/Selection',
);

const meta = Meta(DateRangePickerDialogPreview.new);

final $DateRangePicker = _Story();

/// DateRangePicker
/// https://api.flutter.dev/flutter/material/showDateRangePicker.html
class DateRangePickerDialogPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _dateRangePicker(context);
}

Widget _dateRangePicker(BuildContext context) {
  return Scaffold(
    body: Center(
      child: ElevatedButton(
        onPressed: () async {
          final first = DateTime.now();
          final last = first.add(const Duration(days: 6));
          final result = await showDateRangePicker(
            context: context,
            firstDate: first,
            lastDate: last,
            useRootNavigator: false,
          );
          if (context.mounted) {
            ScaffoldMessenger.maybeOf(context)?.showSnackBar(
              SnackBar(
                content: Text('Result: ${result?.start} - ${result?.end}'),
              ),
            );
          }
        },
        child: const Text('Show DateRangePicker'),
      ),
    ),
  );
}
