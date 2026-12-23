import 'dart:io';

import 'package:layer_lint/src/diagram_generator.dart';

/// `layers.yaml` から Mermaid のレイヤー図を作り、`docs/ARCHITECTURE.md` に書き込む。
void main(List<String> arguments) {
  exitCode = runGenerateDiagram(arguments, out: stdout, err: stderr);
}
