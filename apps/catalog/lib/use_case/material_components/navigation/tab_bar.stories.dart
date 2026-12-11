import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'tab_bar.stories.g.dart';

const component = ComponentMeta(
  name: 'TabBar',
  path: '[Theme Preview]/Navigation',
);

const meta = Meta(TabBarPreview.new);

final $TabBar = _Story();

/// TabBar
/// https://api.flutter.dev/flutter/material/TabBar-class.html
class TabBarPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _tabBar(context);
}

Widget _tabBar(BuildContext context) => DefaultTabController(
  initialIndex: 1,
  length: 3,
  child: Scaffold(
    appBar: AppBar(
      title: const Text('TabBar Sample'),
      bottom: const TabBar(
        tabs: <Widget>[
          Tab(
            icon: Icon(Icons.cloud_outlined),
          ),
          Tab(
            icon: Icon(Icons.beach_access_sharp),
          ),
          Tab(
            icon: Icon(Icons.brightness_5_sharp),
          ),
        ],
      ),
    ),
    body: const TabBarView(
      children: <Widget>[
        Center(
          child: Text("It's cloudy here"),
        ),
        Center(
          child: Text("It's rainy here"),
        ),
        Center(
          child: Text("It's sunny here"),
        ),
      ],
    ),
  ),
);
