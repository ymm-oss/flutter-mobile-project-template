// アプリごとのルートの ProviderScope を Row の中に置くため、lint からはルートに見えない
// ignore_for_file: riverpod_lint/scoped_providers_should_specify_dependencies

import 'package:flutter_app/composition_root/data_sources/shared_preference_data_source.dart';
import 'package:flutter_app/composition_root/repositories/operational_settings_repository.dart';
import 'package:flutter_app/debug/debug_features_impl.dart';
import 'package:flutter_app/main.dart';
import 'package:flutter_app/presentation/providers/debug_features_provider.dart';
import 'package:flutter_app/presentation/providers/force_update_policy_notifier_provider.dart';
import 'package:flutter_app/presentation/providers/maintenance_policy_notifier_provider.dart';
import 'package:flutter_app/presentation/ui/operational_settings/maintenance_page.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:internal_design_ui/i18n.dart';
import 'package:internal_domain_logic/operational_settings/operational_settings_repository.dart';
import 'package:internal_domain_model/operational_settings/operational_settings.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

// multi_device_preview のように、1 つのプロセスで MainApp を同時に複数動かしても
// 壊れないことを確かめる。グローバル変数や static フィールドに GlobalKey を置くと、
// インスタンスどうしでキーを取り合って失敗する。
void main() {
  late SharedPreferences preferences;

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    preferences = await SharedPreferences.getInstance();
  });

  Widget buildApp() {
    final debugFeatures = createDebugFeatures();
    return Expanded(
      child: ProviderScope(
        overrides: [
          sharedPreferencesProvider.overrideWithValue(preferences),
          operationalSettingsRepositoryProvider.overrideWithValue(
            const _DisabledOperationalSettingsRepository(),
          ),
          debugFeaturesProvider.overrideWithValue(debugFeatures),
          ...debugFeatures.overrides,
        ],
        child: const MainApp(),
      ),
    );
  }

  /// MainApp を 2 つ並べて組み立て、それぞれの ProviderContainer を返す。
  Future<(ProviderContainer, ProviderContainer)> pumpTwoApps(
    WidgetTester tester,
  ) async {
    // slang の TranslationProvider はライブラリの中にプロセスで 1 つの GlobalKey を
    // 持つため、アプリの外に 1 つだけ置く。
    await tester.pumpWidget(
      TranslationProvider(
        child: Directionality(
          textDirection: TextDirection.ltr,
          child: Row(children: [buildApp(), buildApp()]),
        ),
      ),
    );
    await tester.pumpAndSettle();

    final apps = find.byType(MainApp);
    return (
      ProviderScope.containerOf(tester.element(apps.at(0))),
      ProviderScope.containerOf(tester.element(apps.at(1))),
    );
  }

  testWidgets('MainApp を 2 つ同時に動かしてもエラーにならない', (tester) async {
    final (first, second) = await pumpTwoApps(tester);

    expect(tester.takeException(), isNull);
    expect(find.byType(MainApp), findsNWidgets(2));
    expect(first, isNot(same(second)));
  });

  testWidgets('強制アップデートの SnackBar は、有効にしたアプリにだけ出る', (tester) async {
    final (first, _) = await pumpTwoApps(tester);
    expect(find.byType(SnackBar), findsNothing);

    first.read(forceUpdatePolicyProvider.notifier).debugEnableForceUpdate();
    await tester.pumpAndSettle();

    final snackBar = find.byType(SnackBar);
    expect(snackBar, findsOneWidget);
    expect(ProviderScope.containerOf(tester.element(snackBar)), same(first));
  });

  testWidgets('メンテナンス画面は、有効にしたアプリにだけ出る', (tester) async {
    final (first, _) = await pumpTwoApps(tester);
    expect(find.byType(MaintenancePage), findsNothing);

    first.read(maintenancePolicyProvider.notifier).debugEnableMaintenanceMode();
    await tester.pumpAndSettle();

    final maintenancePage = find.byType(MaintenancePage);
    expect(maintenancePage, findsOneWidget);
    expect(
      ProviderScope.containerOf(tester.element(maintenancePage)),
      same(first),
    );
  });
}

/// 起動時にメンテナンスも強制アップデートも有効にしないリポジトリ。
///
/// 既定の実装は起動時に強制アップデートを有効にするため、両方のアプリに SnackBar が
/// 出てしまい、どちらのアプリに出たかを確かめられない。
final class _DisabledOperationalSettingsRepository
    implements OperationalSettingsRepository {
  const new();

  @override
  Future<OperationalSettings> getOperationalSettings() async {
    return const OperationalSettings(
      maintenancePolicy: MaintenancePolicy.disabled(),
      forceUpdatePolicy: ForceUpdatePolicy.disabled(),
    );
  }
}
