import 'dart:io';

import 'package:layer_lint/src/layer_config.dart';

/// 図を差し込む範囲の始まりを示すマーカー。
const diagramBeginMarker = '<!-- BEGIN:LAYER_DIAGRAM -->';

/// 図を差し込む範囲の終わりを示すマーカー。
const diagramEndMarker = '<!-- END:LAYER_DIAGRAM -->';

const _stroke = 'stroke:#333,stroke-width:2px';
const _color = 'color:#000000';

/// [config] から、レイヤー・パッケージ構造の Mermaid `flowchart TD` コードブロックを作る（末尾は改行 1 つ）。
///
/// - `diagram: false` のレイヤーと、描くレイヤーがないグループは省略する。
/// - `accessible_from_all` ではないレイヤーから `accessible_from_all` への矢印は省略する。
String generateMermaidDiagram(LayerConfig config) {
  final drawn = [
    for (final layer in config.layers)
      if (layer.diagram) layer,
  ];

  final buffer = StringBuffer()
    ..writeln('```mermaid')
    ..writeln('flowchart TD')
    ..writeln('  %% Style Definitions')
    ..writeln('  classDef directory fill:#f0f8ff,$_stroke,$_color;')
    ..writeln('  classDef package fill:#ffffe0,$_stroke,$_color;')
    ..writeln(
      '  classDef optional fill:#ffffe0,$_stroke,stroke-dasharray:5 5,$_color;',
    );

  for (final group in config.groups) {
    final members = [
      for (final layer in drawn)
        if (layer.groupId == group.id) layer,
    ];
    if (members.isEmpty) {
      continue;
    }
    buffer
      ..writeln()
      ..writeln('  %% ${group.label}')
      ..writeln('  subgraph "${_escapeQuoted(group.label)}"');
    for (var i = 0; i < members.length; i++) {
      final layer = members[i];
      if (i > 0) {
        buffer.writeln();
      }
      buffer
        ..writeln('    ${layer.id}${_nodeLabel(layer)}')
        ..writeln('    class ${layer.id} ${layer.kind.name}');
    }
    buffer.writeln('  end');
  }

  final dependencies = <String>[];
  for (final layer in drawn) {
    final lines = <String>[];
    for (final targetId in layer.allow) {
      final target = config.layerById(targetId);
      if (target == null || !target.diagram) {
        continue;
      }
      if (target.accessibleFromAll && !layer.accessibleFromAll) {
        continue;
      }
      final line = '  ${layer.id} --> ${target.id}';
      if (!lines.contains(line)) {
        lines.add(line);
      }
    }
    if (lines.isNotEmpty) {
      dependencies.add(lines.join('\n'));
    }
  }
  if (dependencies.isNotEmpty) {
    buffer
      ..writeln()
      ..writeln('  %% Dependencies')
      ..writeln(dependencies.join('\n\n'));
  }

  buffer
    ..writeln()
    ..writeln('  %% Legend')
    ..writeln('  subgraph "Legend"')
    ..writeln('    dir_legend[Directory]')
    ..writeln('    class dir_legend directory')
    ..writeln('    pkg_legend[Package]')
    ..writeln('    class pkg_legend package')
    ..writeln('    opt_legend[Optional Package]')
    ..writeln('    class opt_legend optional')
    ..writeln('  end')
    ..writeln('```');
  return buffer.toString();
}

/// Markdown の [markdown] のうち、マーカーで挟まれた範囲を、[config] から作った図に置き換える。
///
/// マーカーが 1 つずつなかったり、順番が逆だったりするときは [FormatException] を投げる。
String replaceDiagram(String markdown, LayerConfig config) {
  final begin = _findUnique(markdown, diagramBeginMarker);
  final end = _findUnique(markdown, diagramEndMarker);
  if (begin > end) {
    throw const FormatException(
      '$diagramBeginMarker が $diagramEndMarker より後ろにあります。順番を直してください。',
    );
  }
  return '${markdown.substring(0, begin + diagramBeginMarker.length)}\n\n'
      '${generateMermaidDiagram(config)}\n'
      '${markdown.substring(end)}';
}

int _findUnique(String text, String marker) {
  final first = text.indexOf(marker);
  if (first < 0) {
    throw FormatException('マーカー $marker が見つかりません。図を差し込む位置に書いてください。');
  }
  if (text.indexOf(marker, first + marker.length) >= 0) {
    throw FormatException('マーカー $marker が複数あります。1 つだけにしてください。');
  }
  return first;
}

String _nodeLabel(Layer layer) {
  final label = layer.label;
  return RegExp(r'^[A-Za-z0-9_]+$').hasMatch(label)
      ? '[$label]'
      : '["${_escapeQuoted(label)}"]';
}

String _escapeQuoted(String text) => text.replaceAll('"', '#quot;');

const _usage = '''
使い方: dart run layer_lint:generate_diagram [--check] [--config <path>] [--output <path>]

layers.yaml から Mermaid のレイヤー図を作り、Markdown のマーカーの間に書き込みます。

オプション:
  --config <path>   layers.yaml のパス（既定: layers.yaml）
  --output <path>   図を書き込む Markdown のパス（既定: docs/ARCHITECTURE.md）
  --check           ファイルを書き換えず、図が古ければ終了コード 1 で終わる
  -h, --help        このメッセージを表示する
''';

/// `generate_diagram` コマンドの本体。終了コードを返す。
///
/// 0: 成功（`--check` のときは図が最新）、1: 失敗（`--check` のときは図が古い）、64: 引数の誤り。
int runGenerateDiagram(
  List<String> arguments, {
  required StringSink out,
  required StringSink err,
}) {
  var configPath = 'layers.yaml';
  var outputPath = 'docs/ARCHITECTURE.md';
  var check = false;

  for (var i = 0; i < arguments.length; i++) {
    final argument = arguments[i];
    switch (argument) {
      case '-h' || '--help':
        out.write(_usage);
        return 0;
      case '--check':
        check = true;
      case '--config' || '--output':
        if (i + 1 >= arguments.length) {
          err.writeln('$argument に値がありません。\n');
          err.write(_usage);
          return 64;
        }
        final value = arguments[++i];
        if (argument == '--config') {
          configPath = value;
        } else {
          outputPath = value;
        }
      default:
        err.writeln('不明な引数です: $argument\n');
        err.write(_usage);
        return 64;
    }
  }

  final configFile = File(configPath);
  if (!configFile.existsSync()) {
    err.writeln('設定ファイルが見つかりません: $configPath');
    return 1;
  }
  final outputFile = File(outputPath);
  if (!outputFile.existsSync()) {
    err.writeln('出力先のファイルが見つかりません: $outputPath');
    return 1;
  }

  final String current;
  final String updated;
  try {
    final config = LayerConfig.parse(
      configFile.readAsStringSync(),
      sourceName: configPath,
    );
    current = outputFile.readAsStringSync();
    updated = replaceDiagram(current, config);
  } on FormatException catch (e) {
    err.writeln('$outputPath: ${e.message}');
    return 1;
  }

  final normalizedCurrent = _normalizeLineEndings(current);
  final normalizedUpdated = _normalizeLineEndings(updated);

  if (normalizedCurrent == normalizedUpdated) {
    out.writeln('$outputPath のレイヤー図は $configPath と一致しています。');
    return 0;
  }

  if (check) {
    err
      ..writeln('$outputPath のレイヤー図が $configPath と一致しません。')
      ..writeln(_firstDifference(normalizedCurrent, normalizedUpdated))
      ..writeln('次のコマンドで図を再生成してください:')
      ..writeln('  dart run layer_lint:generate_diagram');
    return 1;
  }

  outputFile.writeAsStringSync(updated);
  out.writeln('$outputPath のレイヤー図を更新しました。');
  return 0;
}

String _normalizeLineEndings(String text) => text.replaceAll('\r\n', '\n');

/// 2 つの文字列が最初に違う行を、差分の案内として返す。
String _firstDifference(String current, String updated) {
  final currentLines = current.split('\n');
  final updatedLines = updated.split('\n');
  final count = currentLines.length < updatedLines.length
      ? currentLines.length
      : updatedLines.length;
  var line = 0;
  while (line < count && currentLines[line] == updatedLines[line]) {
    line++;
  }
  final currentLine = line < currentLines.length ? currentLines[line] : '(なし)';
  final updatedLine = line < updatedLines.length ? updatedLines[line] : '(なし)';
  return '最初の差分は ${line + 1} 行目です。\n'
      '  現在:   $currentLine\n'
      '  期待:   $updatedLine';
}
