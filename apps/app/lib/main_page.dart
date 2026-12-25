import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:internal_design_ui/i18n.dart';
import 'package:material_ui/material_ui.dart';

class MainPage extends ConsumerWidget {
  const new({
    required this.navigationShell,
    super.key,
  });

  final StatefulNavigationShell navigationShell;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Translations.of(context).bottomTab;
    return Scaffold(
      body: navigationShell,
      bottomNavigationBar: NavigationBar(
        selectedIndex: navigationShell.currentIndex,
        destinations: [
          NavigationDestination(
            label: t.home,
            icon: const Icon(Icons.home),
          ),
          NavigationDestination(
            label: t.settings,
            icon: const Icon(Icons.settings),
          ),
        ],
        onDestinationSelected: (index) {
          navigationShell.goBranch(
            index,
            initialLocation: index == navigationShell.currentIndex,
          );
        },
      ),
    );
  }
}
