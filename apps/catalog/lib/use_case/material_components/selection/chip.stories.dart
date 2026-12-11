import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'chip.stories.g.dart';

const component = ComponentMeta(
  name: 'Chip',
  path: '[Theme Preview]/Selection',
);

const meta = Meta(ChipPreview.new);

final $Chip = _Story();

class ChipPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _chip(context);
}

Widget _chip(BuildContext context) => const Chip(
  avatar: CircleAvatar(),
  label: Text('Aaron Burr'),
);
