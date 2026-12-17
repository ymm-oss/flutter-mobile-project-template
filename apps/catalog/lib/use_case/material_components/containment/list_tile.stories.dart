import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'list_tile.stories.g.dart';

const component = ComponentMeta(
  name: 'ListTile',
  path: '[Theme Preview]/Containment',
);

const meta = Meta(ListTilePreview.new);
const dividerMeta = Meta(ListTilePreview.divider);

final $Default = _Story();
final $Divider = _DividerStory();

/// ListTile
/// https://api.flutter.dev/flutter/material/ListTile-class.html
class ListTilePreview extends StatelessWidget {
  const new({super.key}) : _builder = _defaultListTile;
  const new divider({super.key}) : _builder = _separatedListTile;

  final WidgetBuilder _builder;

  @override
  Widget build(BuildContext context) => _builder(context);
}

final List<Widget> _listTiles = [
  ListTile(
    leading: const CircleAvatar(child: Text('A')),
    title: const Text('Headline'),
    subtitle: const Text('Supporting text'),
    trailing: const Icon(Icons.favorite_rounded),
    onTap: () {},
  ),
  ListTile(
    leading: const CircleAvatar(child: Text('B')),
    title: const Text('Headline'),
    subtitle: const Text(
      //
      // ignore: lines_longer_than_80_chars
      'Longer supporting text to demonstrate how the text wraps and how the leading and trailing widgets are centered vertically with the text.',
    ),
    trailing: const Icon(Icons.favorite_rounded),
    onTap: () {},
  ),
  ListTile(
    leading: const CircleAvatar(child: Text('C')),
    title: const Text('Headline'),
    subtitle: const Text(
      //
      // ignore: lines_longer_than_80_chars
      "Longer supporting text to demonstrate how the text wraps and how setting 'ListTile.isThreeLine = true' aligns leading and trailing widgets to the top vertically with the text.",
    ),
    trailing: const Icon(Icons.favorite_rounded),
    isThreeLine: true,
    onTap: () {},
  ),
];

Widget _defaultListTile(BuildContext context) => Scaffold(
  appBar: AppBar(title: const Text('ListTile Sample')),
  body: ListView(
    children: [
      ..._listTiles,
      ..._listTiles,
      ..._listTiles,
      ..._listTiles,
    ],
  ),
);

Widget _separatedListTile(BuildContext context) => Scaffold(
  appBar: AppBar(title: const Text('Separated ListTile Sample')),
  body: ListView.separated(
    itemCount: _listTiles.length * 4,
    itemBuilder: (context, index) => _listTiles[index % _listTiles.length],
    separatorBuilder: (context, index) => const Divider(
      height: 1,
    ),
  ),
);
