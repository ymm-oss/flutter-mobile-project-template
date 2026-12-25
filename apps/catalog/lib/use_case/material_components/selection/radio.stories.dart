import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'radio.stories.g.dart';

const component = ComponentMeta(
  name: 'Radio',
  path: '[Theme Preview]/Selection',
);

const meta = Meta(RadioPreview.new);

final $Radio = _Story();

/// Radio
/// https://api.flutter.dev/flutter/material/Radio-class.html
class RadioPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _radio(context);
}

Widget _radio(BuildContext context) {
  _SingingCharacter? character = _SingingCharacter.lafayette;

  return StatefulBuilder(
    builder: (context, setState) {
      return Center(
        child: RadioGroup<_SingingCharacter>(
          groupValue: character,
          onChanged: (value) {
            setState(() {
              character = value;
            });
          },
          child: const Column(
            mainAxisSize: MainAxisSize.min,
            children: <Widget>[
              ListTile(
                title: Text('Lafayette'),
                leading: Radio<_SingingCharacter>(
                  value: _SingingCharacter.lafayette,
                ),
              ),
              ListTile(
                title: Text('Thomas Jefferson'),
                leading: Radio<_SingingCharacter>(
                  value: _SingingCharacter.jefferson,
                ),
              ),
            ],
          ),
        ),
      );
    },
  );
}

enum _SingingCharacter { lafayette, jefferson }
