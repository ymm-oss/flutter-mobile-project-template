import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'slider.stories.g.dart';

const component = ComponentMeta(
  name: 'Slider',
  path: '[Theme Preview]/Selection',
);

const meta = Meta(SliderPreview.new);

final $Slider = _Story();

/// Slider
/// https://api.flutter.dev/flutter/material/Slider-class.html
class SliderPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _slider(context);
}

Widget _slider(BuildContext context) {
  var value1 = 30.0;
  return Scaffold(
    body: Center(
      child: StatefulBuilder(
        builder: (context, setState) {
          return Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Slider(
                max: 100,
                value: value1,
                onChanged: (newValue) {
                  setState(() => value1 = newValue);
                },
              ),
              const SizedBox(height: 16),
              const Slider(
                max: 100,
                value: 30,
                onChanged: null,
              ),
            ],
          );
        },
      ),
    ),
  );
}
