import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'switch.stories.g.dart';

const component = ComponentMeta(
  name: 'Switch',
  path: '[Theme Preview]/Selection',
);

const meta = Meta(SwitchPreview.new);
const adaptiveMeta = Meta(SwitchPreview.adaptive);

final $Default = _Story();
final $Adaptive = _AdaptiveStory();

/// Switch
/// https://api.flutter.dev/flutter/material/Switch-class.html
class SwitchPreview extends StatelessWidget {
  const new({super.key}) : _builder = _defaultSwitch;
  const new adaptive({super.key}) : _builder = _adaptiveSwitch;

  final WidgetBuilder _builder;

  @override
  Widget build(BuildContext context) => _builder(context);
}

Widget _defaultSwitch(BuildContext context) {
  var value = false;
  return Scaffold(
    body: Center(
      child: StatefulBuilder(
        builder: (context, setState) {
          return Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Switch(
                value: value,
                onChanged: (newValue) {
                  setState(() => value = newValue);
                },
              ),
              const SizedBox(height: 16),
              const Switch(
                value: false,
                onChanged: null,
              ),
              const SizedBox(height: 16),
              Switch(
                value: value,
                thumbIcon: const WidgetStateProperty<Icon>.fromMap(
                  <WidgetStatesConstraint, Icon>{
                    WidgetState.selected: Icon(Icons.check),
                    WidgetState.any: Icon(Icons.close),
                  },
                ),
                onChanged: (newValue) {
                  setState(() => value = newValue);
                },
              ),
            ],
          );
        },
      ),
    ),
  );
}

Widget _adaptiveSwitch(BuildContext context) {
  var value = false;
  return Scaffold(
    body: Center(
      child: StatefulBuilder(
        builder: (context, setState) {
          return Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Switch.adaptive(
                value: value,
                onChanged: (newValue) {
                  setState(() => value = newValue);
                },
              ),
              const SizedBox(height: 16),
              const Switch.adaptive(
                value: false,
                onChanged: null,
              ),
              const SizedBox(height: 16),
              Switch.adaptive(
                value: value,
                thumbIcon: const WidgetStateProperty<Icon>.fromMap(
                  <WidgetStatesConstraint, Icon>{
                    WidgetState.selected: Icon(Icons.check),
                    WidgetState.any: Icon(Icons.close),
                  },
                ),
                onChanged: (newValue) {
                  setState(() => value = newValue);
                },
              ),
            ],
          );
        },
      ),
    ),
  );
}
