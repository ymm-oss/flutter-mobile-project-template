import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'card.stories.g.dart';

const component = ComponentMeta(
  name: 'Card',
  path: '[Theme Preview]/Containment',
);

const elevatedMeta = Meta(CardPreview.elevated);
const outlinedMeta = Meta(CardPreview.outlined);
const filledMeta = Meta(CardPreview.filled);

final $Elevated = _ElevatedStory();
final $Outlined = _OutlinedStory();
final $Filled = _FilledStory();

/// Card
/// https://api.flutter.dev/flutter/material/Card-class.html
class CardPreview extends StatelessWidget {
  const new elevated({super.key}) : _builder = _elevatedCard;
  const new outlined({super.key}) : _builder = _outlinedCard;
  const new filled({super.key}) : _builder = _filledCard;

  final WidgetBuilder _builder;

  @override
  Widget build(BuildContext context) => _builder(context);
}

class _SampleCard extends StatelessWidget {
  const new({
    required this._name,
  });

  final String _name;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: () {},
      child: SizedBox(
        width: 300,
        height: 100,
        child: Center(child: Text(_name)),
      ),
    );
  }
}

Widget _elevatedCard(BuildContext context) => const Center(
  child: Padding(
    padding: EdgeInsets.all(16),
    child: Card(
      clipBehavior: Clip.hardEdge,
      child: _SampleCard(name: 'Elevated Card'),
    ),
  ),
);

Widget _outlinedCard(BuildContext context) => const Center(
  child: Padding(
    padding: EdgeInsets.all(16),
    child: Card.outlined(
      clipBehavior: Clip.hardEdge,
      child: _SampleCard(name: 'Outlined Card'),
    ),
  ),
);

Widget _filledCard(BuildContext context) => const Center(
  child: Padding(
    padding: EdgeInsets.all(16),
    child: Card.filled(
      clipBehavior: Clip.hardEdge,
      child: _SampleCard(name: 'Filled Card'),
    ),
  ),
);
