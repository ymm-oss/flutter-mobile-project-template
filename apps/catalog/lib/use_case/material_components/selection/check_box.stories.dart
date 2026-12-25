import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'check_box.stories.g.dart';

const component = ComponentMeta(
  name: 'Checkbox',
  path: '[Theme Preview]/Selection',
);

const meta = Meta(CheckboxPreview.new);

final $Default = _Story();

/// Checkbox
/// https://api.flutter.dev/flutter/material/Checkbox-class.html
class CheckboxPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _checkbox(context);
}

Widget _checkbox(BuildContext context) {
  bool? isChecked = true;

  return Center(
    child: StatefulBuilder(
      builder: (context, setState) {
        return Checkbox(
          value: isChecked,
          onChanged: (value) {
            setState(() => isChecked = value);
          },
        );
      },
    ),
  );
}
