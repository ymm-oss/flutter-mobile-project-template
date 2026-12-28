// テスト入力に意図的なタイポ・不一致パターンや git worktree 固有語を含むため、それらだけ cspell から除外する。
// cspell:ignore lyers accesible apix agxdart xdart gitdir worktrees

import 'dart:io';

import 'package:analyzer/file_system/memory_file_system.dart';
import 'package:analyzer/file_system/physical_file_system.dart';
import 'package:analyzer_testing/utilities/extensions/resource_provider.dart';
import 'package:layer_lint/src/layer_config.dart';
import 'package:layer_lint/src/layer_config_loader.dart';
import 'package:path/path.dart' as p;
import 'package:test/test.dart';
import 'package:yaml/yaml.dart';

const _yaml = '''
exclude:
  - "**/test/**"
  - "samples/**"
  - "**/*.g.dart"
  - "**/gen/**"

groups:
  - id: app
    label: App Source Code
  - id: domain
    label: Domain Layer
  - id: util
    label: Util Layer

layers:
  - id: presentation
    match:
      - "package:app/presentation/"
    group: app
    kind: directory
    allow: [domain_model, debug_interface]
  - id: presentation_widgets
    match:
      - "package:app/presentation/widgets/"
    group: app
    kind: directory
    allow: [domain_model]
  - id: debug_impl
    match:
      - "package:app/debug/debug_features_impl.dart"
      - "package:app/debug/routes/"
    group: app
    kind: directory
    label: debug_impl label
    allow: [debug_interface]
  - id: debug_interface
    match:
      - "package:app/debug/debug_features.dart"
    kind: directory
    diagram: false
  - id: domain_model
    match:
      - "package:internal_domain_model/"
    group: domain
    kind: package
  - id: domain_logic
    match:
      - "package:internal_domain_logic/"
    group: domain
    kind: package
    allow: [domain_model]
  - id: api
    match:
      - "package:internal_api_*/"
    group: domain
    kind: optional
    label: api (optional)
  - id: shared
    match:
      - "package:internal_shared/"
    group: util
    kind: package
    accessible_from_all: true
  - id: util_logic
    match:
      - "package:internal_util_logic/"
    group: util
    kind: package
    accessible_from_all: true
  - id: util_ui
    match:
      - "package:internal_util_ui/"
    group: util
    kind: package
    accessible_from_all: true
    allow: [util_logic]
  - id: debug
    match:
      - "package:internal_debug/"
    kind: package
    diagram: false
    allow_all: true
''';

LayerConfig _parse([String yaml = _yaml]) => LayerConfig.parse(yaml);

/// 最小の設定に [layer] を足した YAML。
String _withLayer(String layer) =>
    '''
groups:
  - id: g
    label: G
layers:
  - id: a
    match: ["package:a/"]
    group: g
    kind: package
$layer
''';

void main() {
  group('LayerConfig.parse', () {
    test('exclude, groups, layers を読み込む', () {
      final config = _parse();

      expect(config.exclude, hasLength(4));
      expect(config.groups.map((g) => g.id), ['app', 'domain', 'util']);
      expect(config.groups[1].label, 'Domain Layer');
      expect(config.layers, hasLength(11));

      final presentation = config.layerById('presentation')!;
      expect(presentation.patterns, ['package:app/presentation/']);
      expect(presentation.kind, LayerKind.directory);
      expect(presentation.groupId, 'app');
      expect(presentation.allow, ['domain_model', 'debug_interface']);
    });

    test('省略した項目は既定値になる', () {
      final layer = _parse().layerById('domain_model')!;

      expect(layer.label, 'domain_model');
      expect(layer.diagram, isTrue);
      expect(layer.accessibleFromAll, isFalse);
      expect(layer.allowAll, isFalse);
      expect(layer.allow, isEmpty);
    });

    test('kind を省略したときは package が既定値になる', () {
      final config = LayerConfig.parse('''
groups:
  - {id: g, label: G}
layers:
  - {id: drawn, match: ["package:drawn/"], group: g}
  - {id: hidden, match: ["package:hidden/"], diagram: false}
''');

      expect(config.layerById('drawn')!.kind, LayerKind.package);
      expect(config.layerById('hidden')!.kind, LayerKind.package);
    });

    test('label, diagram, accessible_from_all, allow_all を読み込む', () {
      final config = _parse();

      expect(config.layerById('api')!.label, 'api (optional)');
      expect(config.layerById('api')!.kind, LayerKind.optional);
      expect(config.layerById('debug_interface')!.diagram, isFalse);
      expect(config.layerById('debug_interface')!.groupId, isNull);
      expect(config.layerById('shared')!.accessibleFromAll, isTrue);
      expect(config.layerById('debug')!.allowAll, isTrue);
    });

    test('存在しない id は null を返す', () {
      expect(_parse().layerById('unknown'), isNull);
    });
  });

  group('LayerConfig.parse のバリデーション', () {
    void expectInvalid(String yaml, Pattern message) {
      expect(
        () => LayerConfig.parse(yaml, sourceName: 'test/layers.yaml'),
        throwsA(
          isA<FormatException>().having(
            (e) => e.message,
            'message',
            allOf(contains('test/layers.yaml'), contains(message)),
          ),
        ),
      );
    }

    test('YAML として不正', () {
      expectInvalid('layers: [', 'YAML が不正');
    });

    test('トップレベルがマップではない', () {
      expectInvalid('- a', 'トップレベルはマップ');
    });

    test('未知のトップレベルのキー', () {
      expectInvalid('lyers: []', '未知のキー "lyers"');
    });

    test('layers がない', () {
      expectInvalid('groups: []', 'layers がありません');
    });

    test('layers が空', () {
      expectInvalid('layers: []', 'layers が空です');
    });

    test('グループの id が重複している', () {
      expectInvalid(
        '''
groups:
  - {id: g, label: G}
  - {id: g, label: G2}
layers:
  - {id: a, match: ["package:a/"], group: g, kind: package}
''',
        'groups の id "g" が重複',
      );
    });

    test('グループに label がない', () {
      expectInvalid(
        '''
groups:
  - {id: g}
layers:
  - {id: a, match: ["package:a/"], group: g, kind: package}
''',
        'groups[0] の label',
      );
    });

    test('レイヤーの id が重複している', () {
      expectInvalid(
        '''
groups:
  - {id: g, label: G}
layers:
  - {id: a, match: ["package:a/"], group: g, kind: package}
  - {id: a, match: ["package:b/"], group: g, kind: package}
''',
        'layers の id "a" が重複',
      );
    });

    test('存在しないレイヤーを allow している', () {
      expectInvalid(_withLayer('    allow: [missing]'), 'allow "missing"');
    });

    test('存在しないグループを group にしている', () {
      expectInvalid(
        '''
groups:
  - {id: g, label: G}
layers:
  - {id: a, match: ["package:a/"], group: nope, kind: package}
''',
        'group "nope" は groups に定義されていません',
      );
    });

    test('diagram: true なのに group がない', () {
      expectInvalid(
        '''
layers:
  - {id: a, match: ["package:a/"], kind: package}
''',
        'group が必要です',
      );
    });

    test('kind が不正', () {
      expectInvalid(
        '''
groups:
  - {id: g, label: G}
layers:
  - {id: a, match: ["package:a/"], group: g, kind: dir}
''',
        'kind "dir" は不正',
      );
    });

    test('kind が空文字または文字列ではない', () {
      expectInvalid(
        '''
groups:
  - {id: g, label: G}
layers:
  - {id: a, match: ["package:a/"], group: g, kind: ""}
''',
        'kind は directory | package | optional',
      );
      expectInvalid(
        '''
groups:
  - {id: g, label: G}
layers:
  - {id: a, match: ["package:a/"], group: g, kind: 123}
''',
        'kind は directory | package | optional',
      );
    });

    test('match が空', () {
      expectInvalid(
        '''
groups:
  - {id: g, label: G}
layers:
  - {id: a, match: [], group: g, kind: package}
''',
        'match が空です',
      );
    });

    test('match が package: URI の形式ではない', () {
      expectInvalid(
        '''
groups:
  - {id: g, label: G}
layers:
  - {id: a, match: ["lib/a/"], group: g, kind: package}
''',
        'match "lib/a/"',
      );
    });

    test('match が複数のレイヤーで重複している', () {
      expectInvalid(
        '''
groups:
  - {id: g, label: G}
layers:
  - {id: a, match: ["package:a/"], group: g, kind: package}
  - {id: b, match: ["package:a/"], group: g, kind: package}
''',
        'match "package:a/" が "a" と "b" で重複',
      );
    });

    test('レイヤーに未知のキーがある（typo の検出）', () {
      expectInvalid(_withLayer('    accesible_from_all: true'), 'accesible');
    });

    test('accessible_from_all と allow_all を同時に指定している', () {
      expectInvalid(
        _withLayer('    accessible_from_all: true\n    allow_all: true'),
        'accessible_from_all と allow_all',
      );
    });

    test('diagram が真偽値ではない', () {
      expectInvalid(_withLayer('    diagram: "yes"'), 'diagram は true か false');
    });
  });

  group('LayerConfig.resolveLayer', () {
    final config = _parse();

    String? resolve(String uri) => config.resolveLayer(uri)?.id;

    test('ディレクトリのプレフィックスで解決する', () {
      expect(
        resolve('package:app/presentation/home/page.dart'),
        'presentation',
      );
      expect(resolve('package:internal_domain_model/a/b.dart'), 'domain_model');
    });

    test('より長いディレクトリのプレフィックスを優先する', () {
      expect(
        resolve('package:app/presentation/widgets/button.dart'),
        'presentation_widgets',
      );
      expect(resolve('package:app/presentation/page.dart'), 'presentation');
    });

    test('ファイルの完全一致は、同じディレクトリの別ファイルと区別する', () {
      expect(
        resolve('package:app/debug/debug_features_impl.dart'),
        'debug_impl',
      );
      expect(
        resolve('package:app/debug/debug_features.dart'),
        'debug_interface',
      );
      expect(resolve('package:app/debug/routes/page.dart'), 'debug_impl');
    });

    test('ファイルの完全一致は、前方一致では解決しない', () {
      expect(resolve('package:app/debug/debug_features_impl.dart.bak'), isNull);
      expect(resolve('package:app/debug/debug_features.g.dart'), isNull);
    });

    test('ワイルドカードで解決する', () {
      expect(resolve('package:internal_api_github/client.dart'), 'api');
      expect(resolve('package:internal_api_x/a/b.dart'), 'api');
      expect(resolve('package:internal_api_/client.dart'), 'api');
    });

    test('ワイルドカードはパッケージ名の区切り（/）をまたがない', () {
      expect(resolve('package:internal_api_a/b/internal_api_c.dart'), 'api');
      expect(resolve('package:internal_apix/a.dart'), isNull);
    });

    test('完全一致、ディレクトリ、ワイルドカードの順に優先する', () {
      final config = LayerConfig.parse('''
groups:
  - {id: g, label: G}
layers:
  - {id: wildcard, match: ["package:pkg_*/"], group: g, kind: package}
  - {id: directory, match: ["package:pkg_a/"], group: g, kind: package}
  - {id: nested, match: ["package:pkg_a/src/"], group: g, kind: package}
  - {id: file, match: ["package:pkg_a/src/x.dart"], group: g, kind: package}
''');

      expect(config.resolveLayer('package:pkg_b/x.dart')?.id, 'wildcard');
      expect(config.resolveLayer('package:pkg_a/x.dart')?.id, 'directory');
      expect(config.resolveLayer('package:pkg_a/src/y.dart')?.id, 'nested');
      expect(config.resolveLayer('package:pkg_a/src/x.dart')?.id, 'file');
    });

    test('複数のワイルドカードに一致するときは、ワイルドカード以外の文字が長いほうを優先する', () {
      final config = LayerConfig.parse('''
layers:
  - {id: broad, match: ["package:api_*/"], diagram: false}
  - {id: specific, match: ["package:api_v1_*/"], diagram: false}
''');

      expect(
        config.resolveLayer('package:api_v1_users/a.dart')?.id,
        'specific',
      );
      expect(config.resolveLayer('package:api_v2_users/a.dart')?.id, 'broad');
    });

    test('どのレイヤーにも属さなければ null', () {
      expect(resolve('package:app/unknown/a.dart'), isNull);
      expect(resolve('package:internal_unknown/a.dart'), isNull);
      expect(resolve('package:flutter/material.dart'), isNull);
    });
  });

  group('LayerConfig.isRegisteredPackage', () {
    final config = _parse();

    test('match に書かれたパッケージ名は登録済み', () {
      expect(config.isRegisteredPackage('app'), isTrue);
      expect(config.isRegisteredPackage('internal_domain_model'), isTrue);
    });

    test('ワイルドカードにマッチするパッケージ名は登録済み', () {
      expect(config.isRegisteredPackage('internal_api_github'), isTrue);
    });

    test('書かれていないパッケージ名は未登録', () {
      expect(config.isRegisteredPackage('internal_unknown'), isFalse);
      expect(config.isRegisteredPackage('flutter'), isFalse);
      expect(config.isRegisteredPackage('internal_apix'), isFalse);
    });
  });

  group('LayerConfig.isExcluded', () {
    final config = _parse();

    test('**/test/** は、どの階層の test ディレクトリにもマッチする', () {
      expect(config.isExcluded('test/a_test.dart'), isTrue);
      expect(config.isExcluded('apps/app/test/a_test.dart'), isTrue);
      expect(config.isExcluded('apps/app/test/sub/a_test.dart'), isTrue);
    });

    test('名前に test を含むだけのファイルやディレクトリにはマッチしない', () {
      expect(config.isExcluded('lib/test.dart'), isFalse);
      expect(config.isExcluded('apps/app/lib/latest/a.dart'), isFalse);
      expect(config.isExcluded('apps/app/lib/test_utils/a.dart'), isFalse);
    });

    test('samples/** は、ルート直下の samples だけにマッチする', () {
      expect(config.isExcluded('samples/webview/lib/main.dart'), isTrue);
      expect(config.isExcluded('apps/samples/lib/main.dart'), isFalse);
    });

    test('**/*.g.dart は、拡張子が完全に一致するものだけにマッチする', () {
      expect(config.isExcluded('lib/a.g.dart'), isTrue);
      expect(config.isExcluded('a.g.dart'), isTrue);
      expect(config.isExcluded('lib/a.dart'), isFalse);
      expect(config.isExcluded('lib/a.g.dart.bak'), isFalse);
      expect(config.isExcluded('lib/agxdart'), isFalse);
    });

    test('**/gen/** は gen ディレクトリ配下にマッチする', () {
      expect(config.isExcluded('apps/app/lib/gen/assets/a.dart'), isTrue);
      expect(config.isExcluded('apps/app/lib/general/a.dart'), isFalse);
    });

    test('Windows の区切り文字も扱える', () {
      expect(config.isExcluded(r'apps\app\test\a_test.dart'), isTrue);
      expect(config.isExcluded(r'apps\app\lib\a.dart'), isFalse);
    });
  });

  group('globToRegExp', () {
    test('* は区切りをまたがない', () {
      final regExp = globToRegExp('lib/*.dart');

      expect(regExp.hasMatch('lib/a.dart'), isTrue);
      expect(regExp.hasMatch('lib/sub/a.dart'), isFalse);
    });

    test('** は区切りをまたぐ', () {
      final regExp = globToRegExp('lib/**.dart');

      expect(regExp.hasMatch('lib/sub/a.dart'), isTrue);
    });

    test('? は区切り以外の 1 文字', () {
      final regExp = globToRegExp('a?.dart');

      expect(regExp.hasMatch('ab.dart'), isTrue);
      expect(regExp.hasMatch('abc.dart'), isFalse);
      expect(regExp.hasMatch('a/.dart'), isFalse);
    });

    test('正規表現の特殊文字はそのまま扱う', () {
      final regExp = globToRegExp('a+b(1).dart');

      expect(regExp.hasMatch('a+b(1).dart'), isTrue);
      expect(regExp.hasMatch('aab(1)xdart'), isFalse);
    });
  });

  group('LayerConfig.isAllowed', () {
    final config = _parse();

    bool allowed(String from, String to) =>
        config.isAllowed(config.layerById(from)!, config.layerById(to)!);

    test('同じレイヤー内は常に許可する', () {
      expect(allowed('presentation', 'presentation'), isTrue);
      expect(allowed('shared', 'shared'), isTrue);
    });

    test('allow に書かれたレイヤーは許可する', () {
      expect(allowed('presentation', 'domain_model'), isTrue);
      expect(allowed('domain_logic', 'domain_model'), isTrue);
    });

    test('allow に書かれていないレイヤーは許可しない（ホワイトリスト）', () {
      expect(allowed('presentation', 'domain_logic'), isFalse);
      expect(allowed('domain_model', 'domain_logic'), isFalse);
      expect(allowed('presentation', 'api'), isFalse);
    });

    test('allow は一方向にしか効かない', () {
      expect(allowed('domain_model', 'presentation'), isFalse);
    });

    test('allow は推移的ではない', () {
      final chain = LayerConfig.parse('''
layers:
  - {id: a, match: ["package:a/"], diagram: false, allow: [b]}
  - {id: b, match: ["package:b/"], diagram: false, allow: [c]}
  - {id: c, match: ["package:c/"], diagram: false}
''');

      expect(
        chain.isAllowed(chain.layerById('a')!, chain.layerById('b')!),
        isTrue,
      );
      expect(
        chain.isAllowed(chain.layerById('b')!, chain.layerById('c')!),
        isTrue,
      );
      expect(
        chain.isAllowed(chain.layerById('a')!, chain.layerById('c')!),
        isFalse,
      );
    });

    test('accessible_from_all のレイヤーは、allow なしで参照できる', () {
      expect(allowed('presentation', 'shared'), isTrue);
      expect(allowed('domain_model', 'util_logic'), isTrue);
      expect(allowed('api', 'util_ui'), isTrue);
    });

    test('accessible_from_all のレイヤーから、他のレイヤーへは参照できない', () {
      expect(allowed('shared', 'domain_model'), isFalse);
      expect(allowed('util_logic', 'presentation'), isFalse);
    });

    test('accessible_from_all 同士は、allow に書かない限り参照できない', () {
      expect(allowed('shared', 'util_logic'), isFalse);
      expect(allowed('util_logic', 'util_ui'), isFalse);
      expect(allowed('util_ui', 'util_logic'), isTrue);
    });

    test('allow_all のレイヤーは、すべてのレイヤーを参照できる', () {
      expect(allowed('debug', 'presentation'), isTrue);
      expect(allowed('debug', 'domain_model'), isTrue);
      expect(allowed('debug', 'shared'), isTrue);
    });

    test('allow_all のレイヤーは、参照されるときには特別扱いされない', () {
      expect(allowed('presentation', 'debug'), isFalse);
    });

    test('allow_all のレイヤーも、明示的に allow すれば参照できる', () {
      final config = LayerConfig.parse('''
layers:
  - {id: caller, match: ["package:caller/"], diagram: false, allow: [debug]}
  - {id: other, match: ["package:other/"], diagram: false}
  - {id: debug, match: ["package:debug/"], diagram: false, allow_all: true}
''');

      expect(
        config.isAllowed(
          config.layerById('caller')!,
          config.layerById('debug')!,
        ),
        isTrue,
      );
      expect(
        config.isAllowed(
          config.layerById('other')!,
          config.layerById('debug')!,
        ),
        isFalse,
      );
    });
  });

  group('LayerConfigLoader', () {
    late MemoryResourceProvider provider;
    late LayerConfigLoader loader;
    late DateTime now;

    const searchTtl = Duration(seconds: 10);

    setUp(() {
      provider = MemoryResourceProvider();
      now = DateTime(2026);
      loader = LayerConfigLoader(searchTtl: searchTtl, now: () => now);
    });

    String path(String posixPath) =>
        ResourceProviderExtension(provider).convertPath(posixPath);

    void writeLayers([String yaml = _yaml]) =>
        provider.newFile(path('/repo/layers.yaml'), yaml);

    LayerEnvironment? find(String file) =>
        loader.findEnvironment(provider, path(file));

    test('親ディレクトリをたどって layers.yaml を見つける', () {
      writeLayers();

      final environment = find('/repo/apps/app/lib/main.dart')!;

      expect(environment.configPath, path('/repo/layers.yaml'));
      expect(environment.rootPath, path('/repo'));
      expect(environment.config, isNotNull);
      expect(environment.configError, isNull);
    });

    test('layers.yaml がなければ null', () {
      provider.newFile(path('/repo/apps/app/lib/main.dart'), '');

      expect(find('/repo/apps/app/lib/main.dart'), isNull);
    });

    test('layers.yaml が不正なときは、理由を configError に入れる', () {
      writeLayers('layers: []');

      final environment = find('/repo/lib/a.dart')!;

      expect(environment.config, isNull);
      expect(environment.configError, contains('layers が空です'));
    });

    test('ルートからの相対パスを、区切りを / にして返す', () {
      writeLayers();
      final environment = find('/repo/lib/a.dart')!;

      expect(
        environment.relativePath(path('/repo/apps/app/lib/a.dart')),
        'apps/app/lib/a.dart',
      );
      expect(environment.relativePath(path('/other/lib/a.dart')), isNull);
    });

    group('内部パッケージの判定', () {
      test('ルートに workspace: がなければ、layers.yaml のパッケージと解析中のパッケージ', () {
        writeLayers();
        provider.newFile(path('/repo/pubspec.yaml'), 'name: root');
        final environment = find('/repo/lib/a.dart')!;

        expect(environment.workspacePackages, isNull);
        expect(environment.isInternalPackage('internal_shared'), isTrue);
        expect(environment.isInternalPackage('internal_api_foo'), isTrue);
        expect(environment.isInternalPackage('current'), isFalse);
        expect(
          environment.isInternalPackage('current', currentPackage: 'current'),
          isTrue,
        );
        expect(environment.isInternalPackage('flutter'), isFalse);
      });

      test('ルートに pubspec.yaml がなくても、layers.yaml のパッケージは内部パッケージ', () {
        writeLayers();
        final environment = find('/repo/lib/a.dart')!;

        expect(environment.workspacePackages, isNull);
        expect(environment.isInternalPackage('app'), isTrue);
        expect(environment.isInternalPackage('flutter'), isFalse);
      });

      test('workspace: のメンバーは、layers.yaml に未登録でも内部パッケージ', () {
        writeLayers();
        provider
          ..newFile(
            path('/repo/pubspec.yaml'),
            'name: root\nworkspace:\n  - apps/app\n  - packages/forgotten\n',
          )
          ..newFile(path('/repo/apps/app/pubspec.yaml'), 'name: app')
          ..newFile(
            path('/repo/packages/forgotten/pubspec.yaml'),
            'name: internal_forgotten',
          );
        final environment = find('/repo/lib/a.dart')!;

        expect(environment.workspacePackages, {'app', 'internal_forgotten'});
        expect(environment.isInternalPackage('internal_forgotten'), isTrue);
        expect(
          environment.config!.resolveLayer(
            'package:internal_forgotten/a.dart',
          ),
          isNull,
        );
        expect(environment.isInternalPackage('flutter'), isFalse);
      });

      test('workspace: があるときは、解析中のパッケージでもメンバーでなければ内部ではない', () {
        writeLayers();
        provider
          ..newFile(
            path('/repo/pubspec.yaml'),
            'name: root\nworkspace:\n  - apps/app\n',
          )
          ..newFile(path('/repo/apps/app/pubspec.yaml'), 'name: app');
        final environment = find('/repo/lib/a.dart')!;

        expect(
          environment.isInternalPackage('stray', currentPackage: 'stray'),
          isFalse,
        );
      });

      test('workspace: の * を展開する', () {
        writeLayers();
        provider
          ..newFile(
            path('/repo/pubspec.yaml'),
            'name: root\nworkspace:\n  - packages/*\n  - packages/utils/*\n',
          )
          ..newFile(path('/repo/packages/a/pubspec.yaml'), 'name: pkg_a')
          ..newFile(path('/repo/packages/b/pubspec.yaml'), 'name: pkg_b')
          ..newFile(path('/repo/packages/utils/c/pubspec.yaml'), 'name: pkg_c');
        final environment = find('/repo/lib/a.dart')!;

        expect(environment.workspacePackages, {'pkg_a', 'pkg_b', 'pkg_c'});
      });
    });

    group('再読み込み', () {
      test('layers.yaml が変わったら、読み直す', () {
        writeLayers();
        final before = find('/repo/lib/a.dart')!;

        writeLayers('layers: []');
        final after = find('/repo/lib/a.dart')!;

        expect(before.config, isNotNull);
        expect(after.config, isNull);
        expect(after.configError, contains('layers が空です'));
      });

      test('ルートの pubspec.yaml が変わったら、読み直す', () {
        writeLayers();
        provider.newFile(path('/repo/pubspec.yaml'), 'name: root');
        final before = find('/repo/lib/a.dart')!;
        expect(before.workspacePackages, isNull);

        provider
          ..newFile(
            path('/repo/pubspec.yaml'),
            'name: root\nworkspace:\n  - apps/app\n',
          )
          ..newFile(path('/repo/apps/app/pubspec.yaml'), 'name: app');
        final after = find('/repo/lib/a.dart')!;

        expect(after.workspacePackages, {'app'});
      });
    });

    group('親ディレクトリの探索キャッシュ', () {
      String? configPathOf(String file) => find(file)?.configPath;

      String? packageDirectoryOf(String file) =>
          loader.findPackage(provider, path(file))?.directory;

      void deleteFile(String file) => provider.deleteFile(path(file));

      test('見つかった layers.yaml が消えたら、すぐに探し直す', () {
        writeLayers();
        expect(
          configPathOf('/repo/apps/app/lib/a.dart'),
          path('/repo/layers.yaml'),
        );

        deleteFile('/repo/layers.yaml');

        expect(configPathOf('/repo/apps/app/lib/a.dart'), isNull);
        expect(configPathOf('/repo/apps/app/lib/b.dart'), isNull);
      });

      test('見つからなかった結果はキャッシュせず、あとから作られた layers.yaml を見つける', () {
        provider.newFile(path('/repo/apps/app/lib/a.dart'), '');
        expect(configPathOf('/repo/apps/app/lib/a.dart'), isNull);

        writeLayers();

        expect(
          configPathOf('/repo/apps/app/lib/a.dart'),
          path('/repo/layers.yaml'),
        );
      });

      test('layers.yaml が消えて別のディレクトリに作られたら、新しいほうを見つける', () {
        writeLayers();
        expect(
          configPathOf('/repo/apps/app/lib/a.dart'),
          path('/repo/layers.yaml'),
        );

        deleteFile('/repo/layers.yaml');
        provider.newFile(path('/repo/apps/layers.yaml'), _yaml);

        expect(
          configPathOf('/repo/apps/app/lib/a.dart'),
          path('/repo/apps/layers.yaml'),
        );
      });

      test('これまで通っていないディレクトリでは、より近い layers.yaml をすぐに見つける', () {
        writeLayers();
        expect(configPathOf('/repo/lib/a.dart'), path('/repo/layers.yaml'));

        provider.newFile(path('/repo/packages/x/layers.yaml'), _yaml);

        expect(
          configPathOf('/repo/packages/x/lib/a.dart'),
          path('/repo/packages/x/layers.yaml'),
        );
        expect(
          configPathOf('/repo/packages/y/lib/a.dart'),
          path('/repo/layers.yaml'),
        );
      });

      test('通ったディレクトリに近い layers.yaml が作られたら、searchTtl が過ぎたあとに気づく', () {
        writeLayers();
        expect(
          configPathOf('/repo/apps/app/lib/a.dart'),
          path('/repo/layers.yaml'),
        );

        provider.newFile(path('/repo/apps/app/layers.yaml'), _yaml);
        now = now.add(searchTtl - const Duration(seconds: 1));
        expect(
          configPathOf('/repo/apps/app/lib/a.dart'),
          path('/repo/layers.yaml'),
        );

        now = now.add(const Duration(seconds: 2));
        expect(
          configPathOf('/repo/apps/app/lib/a.dart'),
          path('/repo/apps/app/layers.yaml'),
        );
      });

      test('キャッシュを使った探索は、確かめた時刻を延ばさない', () {
        writeLayers();
        expect(
          configPathOf('/repo/apps/app/lib/a.dart'),
          path('/repo/layers.yaml'),
        );
        provider.newFile(path('/repo/apps/app/layers.yaml'), _yaml);

        // searchTtl の途中でキャッシュを使っても、確かめた時刻は最初のまま。
        now = now.add(const Duration(seconds: 6));
        expect(
          configPathOf('/repo/apps/app/lib/a.dart'),
          path('/repo/layers.yaml'),
        );

        // 最初に確かめてから searchTtl を過ぎたので、再探索して新しいファイルを見つける。
        now = now.add(const Duration(seconds: 5));
        expect(
          configPathOf('/repo/apps/app/lib/a.dart'),
          path('/repo/apps/app/layers.yaml'),
        );
      });

      test('同じディレクトリにある layers.yaml は、期間が過ぎても探索の結果が変わらない', () {
        writeLayers();
        expect(configPathOf('/repo/a.dart'), path('/repo/layers.yaml'));

        now = now.add(const Duration(hours: 1));

        expect(configPathOf('/repo/a.dart'), path('/repo/layers.yaml'));
        expect(configPathOf('/repo/lib/a.dart'), path('/repo/layers.yaml'));
      });

      test('見つかった pubspec.yaml が消えたら、親の pubspec.yaml を探し直す', () {
        provider
          ..newFile(path('/repo/pubspec.yaml'), 'name: root')
          ..newFile(path('/repo/packages/a/pubspec.yaml'), 'name: pkg_a');
        expect(
          packageDirectoryOf('/repo/packages/a/lib/a.dart'),
          path('/repo/packages/a'),
        );

        deleteFile('/repo/packages/a/pubspec.yaml');

        expect(
          packageDirectoryOf('/repo/packages/a/lib/a.dart'),
          path('/repo'),
        );
      });
    });

    test('findPackage は最も近い pubspec.yaml を返す', () {
      provider
        ..newFile(path('/repo/pubspec.yaml'), 'name: root')
        ..newFile(path('/repo/packages/a/pubspec.yaml'), 'name: pkg_a')
        ..newFile(path('/repo/packages/a/bin/tool.dart'), '');

      final package = loader.findPackage(
        provider,
        path('/repo/packages/a/bin/tool.dart'),
      )!;

      expect(package.directory, path('/repo/packages/a'));
      expect(package.info.name, 'pkg_a');
    });

    group('.git の境界', () {
      test('子ディレクトリに .git ファイル（git worktree）があるときは親の layers.yaml を拾わない', () {
        writeLayers();
        provider.newFile(
          path('/repo/.claude/worktrees/wt/.git'),
          'gitdir: /repo/.git/worktrees/wt\n',
        );

        expect(find('/repo/.claude/worktrees/wt/a.dart'), isNull);
        expect(
          find('/repo/.claude/worktrees/wt/apps/app/lib/main.dart'),
          isNull,
        );
      });

      test('子ディレクトリに .git ディレクトリ（通常リポジトリ）があるときは親の layers.yaml を拾わない', () {
        writeLayers();
        provider.newFolder(path('/repo/nested/.git'));

        expect(find('/repo/nested/a.dart'), isNull);
        expect(find('/repo/nested/lib/main.dart'), isNull);
      });

      test('子ディレクトリ自身に .git ファイルと layers.yaml の両方があるときは拾える', () {
        writeLayers();
        provider
          ..newFile(
            path('/repo/.claude/worktrees/wt/.git'),
            'gitdir: /repo/.git/worktrees/wt\n',
          )
          ..newFile(path('/repo/.claude/worktrees/wt/layers.yaml'), _yaml);

        final environment = find(
          '/repo/.claude/worktrees/wt/apps/app/lib/main.dart',
        )!;
        expect(
          environment.configPath,
          path('/repo/.claude/worktrees/wt/layers.yaml'),
        );
      });

      test('子ディレクトリ自身に .git ディレクトリと layers.yaml の両方があるときは拾える', () {
        writeLayers();
        provider
          ..newFolder(path('/repo/nested/.git'))
          ..newFile(path('/repo/nested/layers.yaml'), _yaml);

        final environment = find('/repo/nested/lib/main.dart')!;
        expect(environment.configPath, path('/repo/nested/layers.yaml'));
      });

      test('子ディレクトリの layers.yaml が削除されても、.git を越えて親の layers.yaml を拾わない', () {
        writeLayers();
        provider
          ..newFile(
            path('/repo/wt/.git'),
            'gitdir: /repo/.git/worktrees/wt\n',
          )
          ..newFile(path('/repo/wt/layers.yaml'), _yaml);
        expect(
          find('/repo/wt/lib/a.dart')?.configPath,
          path('/repo/wt/layers.yaml'),
        );

        provider.deleteFile(path('/repo/wt/layers.yaml'));

        expect(find('/repo/wt/lib/a.dart'), isNull);
      });

      test('findPackage も .git を越えて親の pubspec.yaml を拾わない', () {
        provider
          ..newFile(path('/repo/pubspec.yaml'), 'name: root')
          ..newFile(
            path('/repo/wt/.git'),
            'gitdir: /repo/.git/worktrees/wt\n',
          );

        expect(
          loader.findPackage(provider, path('/repo/wt/lib/a.dart')),
          isNull,
        );
      });
    });
  });

  group('このリポジトリの layers.yaml', () {
    final root = _findRepositoryRoot();
    late LayerEnvironment environment;

    setUpAll(() {
      if (root == null) {
        return;
      }
      environment = LayerConfigLoader().findEnvironment(
        PhysicalResourceProvider.INSTANCE,
        p.join(root, 'layers.yaml'),
      )!;
    });

    test(
      '設定ファイルがパースエラーなく読み込める',
      () {
        expect(environment.configError, isNull);
        expect(environment.config, isNotNull);
        expect(environment.config!.layers, isNotEmpty);
      },
      skip: root == null ? 'layers.yaml が見つかりません' : null,
    );

    test(
      'workspace の検査対象パッケージはすべて layers.yaml に登録されている',
      () {
        final repoConfig = environment.config!;
        final rootPubspec = loadYaml(
          File(p.join(root!, 'pubspec.yaml')).readAsStringSync(),
        ) as YamlMap;
        final rawWorkspace = rootPubspec['workspace'];
        if (rawWorkspace is! YamlList) {
          return;
        }
        final workspaceEntries = rawWorkspace.cast<String>();

        final unregistered = <String>[];
        for (final entry in workspaceEntries) {
          if (repoConfig.isExcluded('$entry/lib/a.dart')) {
            continue;
          }
          final pkgPubspec = loadYaml(
            File(
              p.join(root, entry, 'pubspec.yaml'),
            ).readAsStringSync(),
          ) as YamlMap;
          final name = pkgPubspec['name'] as String;
          if (!repoConfig.isRegisteredPackage(name)) {
            unregistered.add('$name ($entry)');
          }
        }

        expect(unregistered, isEmpty);
      },
      skip: root == null ? 'layers.yaml が見つかりません' : null,
    );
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
