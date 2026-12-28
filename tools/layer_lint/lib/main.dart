import 'package:analysis_server_plugin/plugin.dart';
import 'package:analysis_server_plugin/registry.dart';

import 'package:layer_lint/src/layer_import_rule.dart';

/// analysis server が読み込む plugin の入口。
final plugin = LayerLintPlugin();

/// `layers.yaml` に従ってレイヤーの依存方向を検査する plugin。
class LayerLintPlugin extends Plugin {
  @override
  String get name => 'layer_lint';

  @override
  void register(PluginRegistry registry) {
    registry.registerWarningRule(LayerImportRule());
  }
}
