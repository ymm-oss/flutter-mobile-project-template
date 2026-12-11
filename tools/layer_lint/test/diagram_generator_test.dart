import 'dart:io';

import 'package:layer_lint/src/diagram_generator.dart';
import 'package:layer_lint/src/layer_config.dart';
import 'package:path/path.dart' as p;
import 'package:test/test.dart';

const _yaml = '''
groups:
  - {id: app, label: App}
  - {id: domain, label: Domain}
  - {id: unused, label: Unused}
  - {id: util, label: Util}

layers:
  - id: presentation
    match: ["package:app/presentation/"]
    group: app
    kind: directory
    allow: [domain_model, shared, hidden, util_a]
  - id: hidden
    match: ["package:app/hidden/"]
    kind: directory
    diagram: false
    allow: [domain_model]
  - id: domain_model
    match: ["package:domain_model/"]
    group: domain
    kind: package
  - id: api
    match: ["package:api_*/"]
    group: domain
    kind: optional
    label: api (optional)
  - id: shared
    match: ["package:shared/"]
    group: util
    kind: package
    accessible_from_all: true
  - id: util_a
    match: ["package:util_a/"]
    group: util
    kind: package
    accessible_from_all: true
    allow: [shared]
''';

const _stroke = 'stroke:#333,stroke-width:2px';
const _color = 'color:#000000';

final String _expectedDiagram = [
  '```mermaid',
  'flowchart TD',
  '  %% Style Definitions',
  '  classDef directory fill:#f0f8ff,$_stroke,$_color;',
  '  classDef package fill:#ffffe0,$_stroke,$_color;',
  '  classDef optional fill:#ffffe0,$_stroke,stroke-dasharray:5 5,$_color;',
  '',
  '  %% App',
  '  subgraph "App"',
  '    presentation[presentation]',
  '    class presentation directory',
  '  end',
  '',
  '  %% Domain',
  '  subgraph "Domain"',
  '    domain_model[domain_model]',
  '    class domain_model package',
  '',
  '    api["api (optional)"]',
  '    class api optional',
  '  end',
  '',
  '  %% Util',
  '  subgraph "Util"',
  '    shared[shared]',
  '    class shared package',
  '',
  '    util_a[util_a]',
  '    class util_a package',
  '  end',
  '',
  '  %% Dependencies',
  '  presentation --> domain_model',
  '',
  '  util_a --> shared',
  '',
  '  %% Legend',
  '  subgraph "Legend"',
  '    dir_legend[Directory]',
  '    class dir_legend directory',
  '    pkg_legend[Package]',
  '    class pkg_legend package',
  '    opt_legend[Optional Package]',
  '    class opt_legend optional',
  '  end',
  '```',
  '',
].join('\n');

const _doc = '''
# アーキテクチャ

前の文章

<!-- BEGIN:LAYER_DIAGRAM -->
古い図
<!-- END:LAYER_DIAGRAM -->

後ろの文章
''';

void main() {
  final config = LayerConfig.parse(_yaml);

  group('generateMermaidDiagram', () {
    // グループ順・diagram: false・accessible_from_all・ラベル引用符・kind・末尾改行を一括で検証する。
    test('layers.yaml から Mermaid の図を作る', () {
      expect(generateMermaidDiagram(config), _expectedDiagram);
    });

    test('依存がないときは Dependencies を出さず、classDef と Legend は出す', () {
      final diagram = generateMermaidDiagram(
        LayerConfig.parse('''
groups:
  - {id: g, label: G}
layers:
  - {id: a, match: ["package:a/"], group: g, kind: package}
'''),
      );

      expect(diagram, contains('classDef directory'));
      expect(diagram, contains('classDef package'));
      expect(diagram, contains('classDef optional'));
      expect(diagram, contains('subgraph "Legend"'));
      expect(diagram, isNot(contains('%% Dependencies')));
    });

    test('kind を省略したレイヤーは package として描かれる', () {
      final diagram = generateMermaidDiagram(
        LayerConfig.parse('''
groups:
  - {id: g, label: G}
layers:
  - {id: a, match: ["package:a/"], group: g}
'''),
      );

      expect(diagram, contains('class a package'));
    });
  });

  group('replaceDiagram', () {
    test('マーカーの間だけを図に置き換える', () {
      final updated = replaceDiagram(_doc, config);

      expect(
        updated,
        '# アーキテクチャ\n'
        '\n'
        '前の文章\n'
        '\n'
        '$diagramBeginMarker\n'
        '\n'
        '$_expectedDiagram'
        '\n'
        '$diagramEndMarker\n'
        '\n'
        '後ろの文章\n',
      );
    });

    test('2 回目以降は何も変わらない（冪等）', () {
      final once = replaceDiagram(_doc, config);

      expect(replaceDiagram(once, config), once);
    });

    test('BEGIN がなければ FormatException', () {
      expect(
        () => replaceDiagram('text\n$diagramEndMarker\n', config),
        throwsA(
          isA<FormatException>().having(
            (e) => e.message,
            'message',
            contains(diagramBeginMarker),
          ),
        ),
      );
    });

    test('END がなければ FormatException', () {
      expect(
        () => replaceDiagram('$diagramBeginMarker\ntext\n', config),
        throwsA(
          isA<FormatException>().having(
            (e) => e.message,
            'message',
            contains(diagramEndMarker),
          ),
        ),
      );
    });

    test('マーカーが複数あれば FormatException', () {
      expect(
        () => replaceDiagram('$_doc\n$_doc', config),
        throwsA(
          isA<FormatException>().having(
            (e) => e.message,
            'message',
            contains('複数'),
          ),
        ),
      );
    });

    test('END が BEGIN より前にあれば FormatException', () {
      expect(
        () =>
            replaceDiagram('$diagramEndMarker\n$diagramBeginMarker\n', config),
        throwsA(
          isA<FormatException>().having(
            (e) => e.message,
            'message',
            contains('順番'),
          ),
        ),
      );
    });
  });

  group('runGenerateDiagram', () {
    late Directory directory;
    late StringBuffer out;
    late StringBuffer err;

    setUp(() {
      directory = Directory.systemTemp.createTempSync('layer_lint_test');
      out = StringBuffer();
      err = StringBuffer();
      File(p.join(directory.path, 'layers.yaml')).writeAsStringSync(_yaml);
      File(p.join(directory.path, 'ARCHITECTURE.md')).writeAsStringSync(_doc);
    });

    tearDown(() => directory.deleteSync(recursive: true));

    String path(String name) => p.join(directory.path, name);

    String readDoc() => File(path('ARCHITECTURE.md')).readAsStringSync();

    int run(List<String> arguments) => runGenerateDiagram(
      [
        '--config',
        path('layers.yaml'),
        '--output',
        path('ARCHITECTURE.md'),
        ...arguments,
      ],
      out: out,
      err: err,
    );

    test('図を書き込む', () {
      expect(run([]), 0);

      expect(readDoc(), replaceDiagram(_doc, config));
      expect(out.toString(), contains('更新しました'));
    });

    test('--check は、図が古ければ終了コード 1 でファイルを書き換えない', () {
      expect(run(['--check']), 1);

      expect(readDoc(), _doc);
      expect(err.toString(), contains('一致しません'));
      expect(err.toString(), contains('dart run layer_lint:generate_diagram'));
      expect(err.toString(), isNot(contains('mise run gen')));
      expect(err.toString(), contains('最初の差分は'));
    });

    test('--check は、図が最新なら終了コード 0', () {
      expect(run([]), 0);
      final before = readDoc();

      expect(run(['--check']), 0);

      expect(readDoc(), before);
      expect(err.toString(), isEmpty);
    });

    test('--check は、CRLF で書かれた最新の図でも終了コード 0', () {
      expect(run([]), 0);
      final crlfDoc = readDoc().replaceAll('\n', '\r\n');
      File(path('ARCHITECTURE.md')).writeAsStringSync(crlfDoc);

      expect(run(['--check']), 0);

      expect(readDoc(), crlfDoc);
      expect(err.toString(), isEmpty);
    });

    test('--check は、CRLF で書かれた古い図なら終了コード 1', () {
      final crlfOutdated = _doc.replaceAll('\n', '\r\n');
      File(path('ARCHITECTURE.md')).writeAsStringSync(crlfOutdated);

      expect(run(['--check']), 1);

      expect(readDoc(), crlfOutdated);
      expect(err.toString(), contains('一致しません'));
    });

    test('書き込みを繰り返しても結果は変わらない', () {
      expect(run([]), 0);
      final once = readDoc();

      expect(run([]), 0);

      expect(readDoc(), once);
      expect(out.toString(), contains('一致しています'));
    });

    test('マーカーがなければ終了コード 1', () {
      File(path('ARCHITECTURE.md')).writeAsStringSync('マーカーなし\n');

      expect(run([]), 1);

      expect(err.toString(), contains(diagramBeginMarker));
      expect(readDoc(), 'マーカーなし\n');
    });

    test('マーカーがなければ --check も終了コード 1', () {
      File(path('ARCHITECTURE.md')).writeAsStringSync('マーカーなし\n');

      expect(run(['--check']), 1);
    });

    test('layers.yaml が不正なら終了コード 1', () {
      File(path('layers.yaml')).writeAsStringSync('layers: []');

      expect(run([]), 1);

      expect(err.toString(), contains('layers が空です'));
    });

    test('layers.yaml がなければ終了コード 1', () {
      File(path('layers.yaml')).deleteSync();

      expect(run([]), 1);

      expect(err.toString(), contains('設定ファイルが見つかりません'));
    });

    test('出力先がなければ終了コード 1', () {
      File(path('ARCHITECTURE.md')).deleteSync();

      expect(run([]), 1);

      expect(err.toString(), contains('出力先のファイルが見つかりません'));
    });

    test('不明な引数は終了コード 64', () {
      expect(run(['--unknown']), 64);

      expect(err.toString(), contains('--unknown'));
    });

    test('値のないオプションは終了コード 64', () {
      final code = runGenerateDiagram(['--config'], out: out, err: err);

      expect(code, 64);
    });

    test('--help は使い方を出して終了コード 0', () {
      final code = runGenerateDiagram(['--help'], out: out, err: err);

      expect(code, 0);
      expect(out.toString(), contains('--check'));
      expect(out.toString(), contains('dart run layer_lint:generate_diagram'));
      expect(out.toString(), isNot(contains('mise run gen')));
      expect(out.toString(), isNot(contains('bin/generate_diagram.dart')));
    });
  });

  group('このリポジトリの layers.yaml', () {
    final root = _findRepositoryRoot();

    test('現在の layers.yaml から図が生成でき、docs/ARCHITECTURE.md の記載と一致する', () {
      final configPath = p.join(root!, 'layers.yaml');
      final architecturePath = p.join(root, 'docs', 'ARCHITECTURE.md');
      final repositoryConfig = LayerConfig.parse(
        File(configPath).readAsStringSync(),
        sourceName: configPath,
      );

      final diagram = generateMermaidDiagram(repositoryConfig);
      expect(diagram, contains('flowchart TD'));

      final out = StringBuffer();
      final err = StringBuffer();
      final code = runGenerateDiagram(
        ['--check', '--config', configPath, '--output', architecturePath],
        out: out,
        err: err,
      );
      expect(code, 0, reason: err.toString());
    }, skip: root == null ? 'layers.yaml が見つかりません' : null);
  });
}

String? _findRepositoryRoot() {
  var directory = Directory.current.absolute;
  while (true) {
    if (File(p.join(directory.path, 'layers.yaml')).existsSync()) {
      return directory.path;
    }
    if (FileSystemEntity.typeSync(p.join(directory.path, '.git')) !=
        FileSystemEntityType.notFound) {
      return null;
    }
    final parent = directory.parent;
    if (parent.path == directory.path) {
      return null;
    }
    directory = parent;
  }
}
