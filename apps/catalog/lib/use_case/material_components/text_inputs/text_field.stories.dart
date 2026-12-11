import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'text_field.stories.g.dart';

const component = ComponentMeta(
  name: 'TextField',
  path: '[Theme Preview]/TextInputs',
);

const meta = Meta(TextFieldPreview.new);
const outlineMeta = Meta(TextFieldPreview.outline);

final $Default = _Story();
final $Outline = _OutlineStory();

/// TextField
/// https://api.flutter.dev/flutter/material/TextField-class.html
class TextFieldPreview extends StatelessWidget {
  const new({super.key, this.obscureText = false})
    : _decoration = const InputDecoration(
        labelText: 'Label Text',
        helperText: 'Helper Text',
        hintText: 'Hint Text',
      );
  const new outline({super.key, this.obscureText = false})
    : _decoration = const InputDecoration(
        labelText: 'Outlined',
        hintText: 'hint text',
        helperText: 'supporting text',
        border: OutlineInputBorder(),
      );

  final bool obscureText;
  final InputDecoration _decoration;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(8),
          child: TextField(
            obscureText: obscureText,
            decoration: _decoration,
          ),
        ),
      ),
    );
  }

  @override
  void debugFillProperties(DiagnosticPropertiesBuilder properties) {
    super.debugFillProperties(properties);
    properties.add(DiagnosticsProperty<bool>('obscureText', obscureText));
  }
}
