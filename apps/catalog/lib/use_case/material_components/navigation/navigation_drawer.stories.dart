import 'package:material_ui/material_ui.dart';
import 'package:widgetbook/widgetbook.dart';

part 'navigation_drawer.stories.g.dart';

const component = ComponentMeta(
  name: 'NavigationDrawer',
  path: '[Theme Preview]/Navigation',
);

const meta = Meta(NavigationDrawerPreview.new);

final $NavigationDrawer = _Story();

/// NavigationDrawer
/// https://api.flutter.dev/flutter/material/NavigationDrawer-class.html
class NavigationDrawerPreview extends StatelessWidget {
  const new({super.key});

  @override
  Widget build(BuildContext context) => _navigationDrawer(context);
}

//
// ignore_for_file: diagnostic_describe_all_properties

class _ExampleDestination {
  const new(this.label, this.icon, this.selectedIcon);

  final String label;
  final Widget icon;
  final Widget selectedIcon;
}

const _destinations = <_ExampleDestination>[
  _ExampleDestination(
    'Messages',
    Icon(Icons.widgets_outlined),
    Icon(Icons.widgets),
  ),
  _ExampleDestination(
    'Profile',
    Icon(Icons.format_paint_outlined),
    Icon(Icons.format_paint),
  ),
  _ExampleDestination(
    'Settings',
    Icon(Icons.settings_outlined),
    Icon(Icons.settings),
  ),
];

class _NavigationDrawerExample extends StatefulWidget {
  const new();

  @override
  State<_NavigationDrawerExample> createState() =>
      _NavigationDrawerExampleState();
}

class _NavigationDrawerExampleState extends State<_NavigationDrawerExample> {
  final scaffoldKey = GlobalKey<ScaffoldState>();

  var _screenIndex = 0;
  late bool showNavigationDrawer;

  void handleScreenChanged(int selectedScreen) {
    setState(() {
      _screenIndex = selectedScreen;
    });
  }

  void openDrawer() {
    scaffoldKey.currentState!.openEndDrawer();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(),
      key: scaffoldKey,
      body: SafeArea(
        bottom: false,
        top: false,
        child: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.spaceEvenly,
            children: <Widget>[
              Text('Page Index = $_screenIndex'),
              ElevatedButton(
                onPressed: openDrawer,
                child: const Text('Open Drawer'),
              ),
            ],
          ),
        ),
      ),
      endDrawer: NavigationDrawer(
        onDestinationSelected: handleScreenChanged,
        selectedIndex: _screenIndex,
        children: <Widget>[
          const Padding(
            padding: EdgeInsets.fromLTRB(28, 16, 16, 10),
            child: Text(
              'Header',
            ),
          ),
          ..._destinations.map(
            (destination) {
              return NavigationDrawerDestination(
                label: Text(destination.label),
                icon: destination.icon,
                selectedIcon: destination.selectedIcon,
              );
            },
          ),
          const Padding(
            padding: EdgeInsets.fromLTRB(28, 16, 28, 10),
            child: Divider(),
          ),
        ],
      ),
    );
  }
}

Widget _navigationDrawer(BuildContext context) =>
    const _NavigationDrawerExample();
