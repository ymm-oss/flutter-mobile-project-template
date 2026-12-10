import 'package:analyzer/dart/analysis/features.dart';
import 'package:analyzer_testing/analysis_rule/analysis_rule.dart';
import 'package:analyzer_testing/utilities/utilities.dart';
import 'package:layer_lint/src/layer_import_rule.dart';
import 'package:test/test.dart';
import 'package:test_reflective_loader/test_reflective_loader.dart';

// test_reflective_loader は `test_` で始まるメソッドをテストとして実行する。
// ignore_for_file: non_constant_identifier_names

void main() {
  defineReflectiveSuite(() {
    defineReflectiveTests(LayerImportRuleTest);
    defineReflectiveTests(LayerImportRuleEnhancedPartsTest);
  });
}

/// テスト用の `layers.yaml`。解析対象のパッケージ名は `test`。
const _layersYaml = '''
exclude:
  - "**/test/**"
  - "samples/**"
  - "**/*.g.dart"

groups:
  - {id: app, label: App}
  - {id: domain, label: Domain}
  - {id: infrastructure, label: Infrastructure}
  - {id: debug, label: Debug}
  - {id: util, label: Util}

layers:
  - id: presentation
    match: ["package:test/presentation/"]
    group: app
    kind: directory
    allow: [composition_root, domain_model, debug_interface]
  - id: composition_root
    match: ["package:test/composition_root/"]
    group: app
    kind: directory
    allow: [infrastructure, domain_logic]
  - id: router
    match: ["package:test/router/"]
    group: app
    kind: directory
    allow: [presentation]
  - id: data
    match: ["package:test/data/"]
    group: app
    kind: directory
    allow: [domain_model, api]
  - id: tool
    match: ["package:test/bin/"]
    group: app
    kind: directory
    allow: [domain_model]
  - id: debug_impl
    match: ["package:test/debug/debug_features_impl.dart"]
    group: app
    kind: directory
    allow: [debug_interface, debug]
  - id: debug_interface
    match: ["package:test/debug/debug_features.dart"]
    group: app
    kind: directory
  - id: infrastructure
    match: ["package:internal_infrastructure/"]
    group: infrastructure
    kind: package
    allow: [domain_model, domain_logic, api]
  - id: api
    match: ["package:internal_api_*/"]
    group: infrastructure
    kind: optional
  - id: domain_model
    match: ["package:internal_domain_model/"]
    group: domain
    kind: package
  - id: domain_logic
    match: ["package:internal_domain_logic/"]
    group: domain
    kind: package
    allow: [domain_model]
  - id: debug
    match: ["package:internal_debug/"]
    group: debug
    kind: package
    allow_all: true
  - id: shared
    match: ["package:internal_shared/"]
    group: util
    kind: package
    accessible_from_all: true
  - id: util_logic
    match: ["package:internal_util_logic/"]
    group: util
    kind: package
    accessible_from_all: true
  - id: util_ui
    match: ["package:internal_util_ui/"]
    group: util
    kind: package
    accessible_from_all: true
    allow: [util_logic]
  - id: util_a
    match: ["package:test/util_a/"]
    group: util
    kind: directory
    accessible_from_all: true
  - id: util_b
    match: ["package:test/util_b/"]
    group: util
    kind: directory
    accessible_from_all: true
    allow: [util_a]
''';

const _header = '// ignore_for_file: unused_import';

const _targetPackages = [
  'internal_infrastructure',
  'internal_api_github',
  'internal_domain_model',
  'internal_domain_logic',
  'internal_debug',
  'internal_shared',
  'internal_util_logic',
  'internal_util_ui',
  'internal_forgotten',
  'external_pkg',
];

const _targetFiles = [
  'lib/presentation/page.dart',
  'lib/presentation/other.dart',
  'lib/composition_root/provider.dart',
  'lib/router/router.dart',
  'lib/data/source.dart',
  'lib/debug/debug_features.dart',
  'lib/debug/debug_features_impl.dart',
  'lib/unlisted/unlisted.dart',
  'lib/util_a/a.dart',
  'lib/util_b/b.dart',
];

abstract class _LayerImportRuleTestBase extends AnalysisRuleTest {
  @override
  void setUp() {
    rule = LayerImportRule();
    for (final name in _targetPackages) {
      newPackage(name).addFile('lib/a.dart', '');
    }
    for (final file in _targetFiles) {
      newFile('$testPackageRootPath/$file', '');
    }
    newFile('$testPackageRootPath/layers.yaml', _layersYaml);
    super.setUp();
  }

  String get _lib => testPackageLibPath;

  /// [filePath] に [body] を書いて解析し、[lints] の診断だけが出ることを確かめる。
  ///
  /// [lints] は、診断を出す位置の文字列リテラル（引用符を含む）と、
  /// メッセージに含まれるべき文字列。
  Future<void> _assertLints(
    String filePath,
    String body, [
    List<(String, List<Pattern>)> lints = const [],
  ]) async {
    final content = '$_header\n$body';
    newFile(filePath, content);
    await assertDiagnosticsInFile(filePath, [
      for (final (literal, messages) in lints)
        lint(
          _offsetOf(content, literal),
          literal.length,
          messageContainsAll: messages,
          correctionContains: 'layers.yaml',
        ),
    ]);
  }

  int _offsetOf(String content, String literal) {
    final offset = content.indexOf(literal);
    expect(offset, isNonNegative, reason: '$literal が見つかりません');
    return offset;
  }
}

@reflectiveTest
class LayerImportRuleTest extends _LayerImportRuleTestBase {
  Future<void> test_allowed_import() async {
    await _assertLints('$_lib/presentation/page.dart', '''
import 'package:internal_domain_model/a.dart';
import 'package:test/composition_root/provider.dart';
import 'package:test/debug/debug_features.dart';
''');
  }

  Future<void> test_sameLayer_isAlwaysAllowed() async {
    await _assertLints('$_lib/presentation/page.dart', '''
import 'package:test/presentation/other.dart';
''');
  }

  Future<void> test_sameLayer_relativeImport() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      "import 'other.dart';",
    );
  }

  Future<void> test_forbidden_import() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      '''
import 'package:internal_domain_model/a.dart';
import 'package:internal_infrastructure/a.dart';
''',
      [
        (
          "'package:internal_infrastructure/a.dart'",
          ['presentation', 'infrastructure', '許可されていません'],
        ),
      ],
    );
  }

  Future<void> test_allowList_isNotTransitive() async {
    // composition_root -> domain_logic -> domain_model は許可されているが、
    // composition_root -> domain_model は allow にないので禁止。
    await _assertLints(
      '$_lib/composition_root/provider.dart',
      '''
import 'package:internal_domain_logic/a.dart';
import 'package:internal_domain_model/a.dart';
''',
      [
        (
          "'package:internal_domain_model/a.dart'",
          ['composition_root', 'domain_model'],
        ),
      ],
    );
  }

  Future<void> test_allowList_isOneWay_allowedDirection() async {
    await _assertLints(
      '$_lib/router/router.dart',
      "import 'package:test/presentation/page.dart';",
    );
  }

  Future<void> test_allowList_isOneWay_reverseDirection() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      "import 'package:test/router/router.dart';",
      [
        ("'package:test/router/router.dart'", ['presentation', 'router']),
      ],
    );
  }

  Future<void> test_forbidden_export() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      '''
export 'package:internal_domain_model/a.dart';
export 'package:internal_infrastructure/a.dart';
''',
      [
        (
          "'package:internal_infrastructure/a.dart'",
          ['presentation', 'infrastructure'],
        ),
      ],
    );
  }

  Future<void> test_relativeImport_allowed() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      "import '../composition_root/provider.dart';",
    );
  }

  Future<void> test_relativeImport_forbidden() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      "import '../router/router.dart';",
      [
        ("'../router/router.dart'", ['presentation', 'router']),
      ],
    );
  }

  Future<void> test_relativeExport_forbidden() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      "export '../data/source.dart';",
      [
        ("'../data/source.dart'", ['presentation', 'data']),
      ],
    );
  }

  Future<void> test_conditionalImport_checksEveryAlternative() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      '''
import 'package:internal_domain_model/a.dart'
    if (dart.library.io) 'package:internal_infrastructure/a.dart'
    if (dart.library.html) '../router/router.dart';
''',
      [
        (
          "'package:internal_infrastructure/a.dart'",
          ['presentation', 'infrastructure'],
        ),
        ("'../router/router.dart'", ['presentation', 'router']),
      ],
    );
  }

  Future<void> test_conditionalExport_checksEveryAlternative() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      '''
export 'package:internal_domain_model/a.dart'
    if (dart.library.io) 'package:internal_infrastructure/a.dart';
''',
      [
        (
          "'package:internal_infrastructure/a.dart'",
          ['presentation', 'infrastructure'],
        ),
      ],
    );
  }

  Future<void> test_debugFeaturesImpl_isDistinguishedFromDebugFeatures() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      "import 'package:test/debug/debug_features.dart';",
    );
    await _assertLints(
      '$_lib/presentation/other.dart',
      "import 'package:test/debug/debug_features_impl.dart';",
      [
        (
          "'package:test/debug/debug_features_impl.dart'",
          ['presentation', 'debug_impl'],
        ),
      ],
    );
  }

  Future<void> test_debugFeaturesImpl_canReferenceDebugLayer() async {
    await _assertLints(
      '$_lib/debug/debug_features_impl.dart',
      '''
import 'package:internal_debug/a.dart';
import 'package:internal_infrastructure/a.dart';
import 'package:test/debug/debug_features.dart';
''',
      [
        (
          "'package:internal_infrastructure/a.dart'",
          ['debug_impl', 'infrastructure'],
        ),
      ],
    );
  }

  Future<void> test_debugFeatures_cannotReferenceDebugLayer() async {
    await _assertLints(
      '$_lib/debug/debug_features.dart',
      "import 'package:internal_debug/a.dart';",
      [
        ("'package:internal_debug/a.dart'", ['debug_interface', 'debug']),
      ],
    );
  }

  Future<void> test_debugLayer_isOnlyReferencedByAllow() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      "import 'package:internal_debug/a.dart';",
      [
        ("'package:internal_debug/a.dart'", ['presentation', 'debug']),
      ],
    );
  }

  Future<void> test_accessibleFromAll_isReferencedByAnyLayer() async {
    await _assertLints('$_lib/presentation/page.dart', '''
import 'package:internal_shared/a.dart';
import 'package:internal_util_logic/a.dart';
import 'package:internal_util_ui/a.dart';
import 'package:test/util_a/a.dart';
import 'package:test/util_b/b.dart';
''');
    await _assertLints('$_lib/data/source.dart', '''
import 'package:internal_shared/a.dart';
import 'package:internal_util_logic/a.dart';
''');
  }

  Future<void> test_accessibleFromAll_cannotReferenceOtherLayers() async {
    await _assertLints(
      '$_lib/util_a/a.dart',
      '''
import 'package:internal_domain_model/a.dart';
import 'package:test/presentation/page.dart';
''',
      [
        (
          "'package:internal_domain_model/a.dart'",
          ['util_a', 'domain_model'],
        ),
        ("'package:test/presentation/page.dart'", ['util_a', 'presentation']),
      ],
    );
  }

  Future<void> test_accessibleFromAll_cannotReferenceEachOther() async {
    await _assertLints(
      '$_lib/util_a/a.dart',
      "import 'package:test/util_b/b.dart';",
      [
        ("'package:test/util_b/b.dart'", ['util_a', 'util_b']),
      ],
    );
  }

  Future<void> test_accessibleFromAll_explicitAllowBetweenThem() async {
    await _assertLints(
      '$_lib/util_b/b.dart',
      "import 'package:test/util_a/a.dart';",
    );
  }

  Future<void> test_exclude_testDirectory() async {
    await _assertLints(
      '$_lib/presentation/test/page_test.dart',
      "import 'package:internal_infrastructure/a.dart';",
    );
  }

  Future<void> test_exclude_generatedFile() async {
    await _assertLints(
      '$_lib/presentation/page.g.dart',
      "import 'package:internal_infrastructure/a.dart';",
    );
  }

  Future<void> test_exclude_samples() async {
    await _assertLints(
      '$testPackageRootPath/samples/app/lib/main.dart',
      "import 'package:internal_infrastructure/a.dart';",
    );
  }

  Future<void> test_wildcard_internalApi() async {
    await _assertLints('$_lib/data/source.dart', '''
import 'package:internal_api_github/a.dart';
import 'package:internal_domain_model/a.dart';
''');
    await _assertLints(
      '$_lib/presentation/page.dart',
      "import 'package:internal_api_github/a.dart';",
      [
        ("'package:internal_api_github/a.dart'", ['presentation', 'api']),
      ],
    );
  }

  Future<void> test_unregisteredTarget_inCurrentPackage() async {
    await _assertLints(
      '$_lib/presentation/page.dart',
      "import 'package:test/unlisted/unlisted.dart';",
      [
        (
          "'package:test/unlisted/unlisted.dart'",
          ['package:test/unlisted/unlisted.dart', '登録されていません'],
        ),
      ],
    );
  }

  Future<void> test_unregisteredTarget_workspacePackage() async {
    newFile(
      testPackagePubspecPath,
      'name: test\nworkspace:\n  - ../../package/internal_forgotten\n',
    );
    newFile(
      '/package/internal_forgotten/pubspec.yaml',
      'name: internal_forgotten\n',
    );
    await _assertLints(
      '$_lib/presentation/page.dart',
      '''
import 'package:internal_forgotten/a.dart';
import 'package:external_pkg/a.dart';
''',
      [
        (
          "'package:internal_forgotten/a.dart'",
          ['internal_forgotten', '登録されていません'],
        ),
      ],
    );
  }

  Future<void> test_unregisteredSource_isReportedOncePerFile() async {
    await _assertLints(
      '$_lib/unlisted/unlisted.dart',
      '''
import 'package:internal_domain_model/a.dart';
import 'package:internal_shared/a.dart';
''',
      [
        (
          "'package:internal_domain_model/a.dart'",
          ['package:test/unlisted/unlisted.dart', '登録されていません'],
        ),
      ],
    );
  }

  Future<void> test_externalPackageAndDartCore_areNotChecked() async {
    await _assertLints('$_lib/presentation/page.dart', '''
import 'dart:async';
import 'package:external_pkg/a.dart';
''');
  }

  Future<void> test_sourceWithoutPackageUri_usesPubspecName() async {
    final tool = '$testPackageRootPath/bin/tool.dart';
    await _assertLints(
      tool,
      '''
import 'package:internal_domain_model/a.dart';
import 'package:internal_infrastructure/a.dart';
import '../lib/presentation/page.dart';
''',
      [
        (
          "'package:internal_infrastructure/a.dart'",
          ['tool', 'infrastructure'],
        ),
        ("'../lib/presentation/page.dart'", ['tool', 'presentation']),
      ],
    );
  }

  void _deleteLayersYaml() {
    resourceProvider
        .getFile(convertPath('$testPackageRootPath/layers.yaml'))
        .delete();
  }

  Future<void> test_noLayersYaml_isReportedOncePerFile() async {
    _deleteLayersYaml();
    await _assertLints(
      '$_lib/presentation/page.dart',
      '''
import 'package:internal_domain_model/a.dart';
import 'package:internal_infrastructure/a.dart';
''',
      [
        (
          "'package:internal_domain_model/a.dart'",
          ['layers.yaml が見つからない'],
        ),
      ],
    );
  }

  Future<void> test_noLayersYaml_correctionSuggestsRemovingPlugin() async {
    _deleteLayersYaml();
    const literal = "'package:internal_domain_model/a.dart'";
    const content = '$_header\nimport $literal;';
    final path = '$_lib/presentation/page.dart';
    newFile(path, content);
    await assertDiagnosticsInFile(path, [
      lint(
        _offsetOf(content, literal),
        literal.length,
        correctionContains: 'plugins から layer_lint も削除',
      ),
    ]);
  }

  Future<void> test_noLayersYaml_isReportedForSourceWithoutPackageUri() async {
    _deleteLayersYaml();
    await _assertLints(
      '$testPackageRootPath/bin/tool.dart',
      "import 'package:internal_domain_model/a.dart';",
      [
        (
          "'package:internal_domain_model/a.dart'",
          ['layers.yaml が見つからない'],
        ),
      ],
    );
  }

  Future<void> test_noLayersYaml_withoutDirectives_reportsNothing() async {
    _deleteLayersYaml();
    await _assertLints('$_lib/presentation/page.dart', 'class A {}');
  }

  Future<void> test_noLayersYaml_fileOutsidePackage_reportsNothing() async {
    // pubspec.yaml を持つパッケージに属さないファイルは、探すべき設定を決められない。
    _deleteLayersYaml();
    final directory = '$workspaceRootPath/loose';
    newAnalysisOptionsYamlFile(
      directory,
      analysisOptionsContent(rules: [rule.name]),
    );
    await _assertLints('$directory/a.dart', "import 'dart:async';");
  }

  Future<void> test_nearestLayersYaml_takesPrecedence() async {
    // scripts/check-layer-lint.sh のスモーク検証は、この挙動を前提にしている。
    newFile('$_lib/presentation/nested/layers.yaml', '''
layers:
  - id: other
    match: ["package:other/"]
    kind: package
    diagram: false
''');
    await _assertLints(
      '$_lib/presentation/nested/page.dart',
      "import 'package:external_pkg/a.dart';",
      [
        (
          "'package:external_pkg/a.dart'",
          ['package:test/presentation/nested/page.dart', '登録されていません'],
        ),
      ],
    );
  }

  Future<void> test_invalidLayersYaml_isReportedOncePerFile() async {
    newFile('$testPackageRootPath/layers.yaml', 'layers: []');
    await _assertLints(
      '$_lib/presentation/page.dart',
      '''
import 'package:internal_domain_model/a.dart';
import 'package:internal_infrastructure/a.dart';
''',
      [
        (
          "'package:internal_domain_model/a.dart'",
          ['layers.yaml の読み込みに失敗', 'layers が空です'],
        ),
      ],
    );
  }

  Future<void> test_nonInternalPackage_isNotChecked() async {
    // workspace: があるとき、メンバーでも layers.yaml に登録されてもいないパッケージは検査しない。
    newFile(
      testPackagePubspecPath,
      'name: root\nworkspace:\n  - tools/member\n',
    );
    newFile('$testPackageRootPath/tools/member/pubspec.yaml', 'name: member');
    newFile('$testPackageRootPath/tools/stray/pubspec.yaml', 'name: stray');
    await _assertLints(
      '$testPackageRootPath/tools/stray/lib/a.dart',
      "import 'package:internal_infrastructure/a.dart';",
    );
  }

  Future<void> test_invalidLayersYaml_withoutDirectives_reportsNothing() async {
    newFile('$testPackageRootPath/layers.yaml', 'layers: []');
    await _assertLints('$_lib/presentation/page.dart', 'class A {}');
  }

  Future<void>
  test_unregisteredSource_withoutDirectives_reportsNothing() async {
    await _assertLints('$_lib/unlisted/unlisted.dart', 'class A {}');
  }

  Future<void> test_partFile_libraryIsStillChecked() async {
    newFile('$_lib/presentation/page.g.dart', "part of 'page.dart';");
    await _assertLints(
      '$_lib/presentation/page.dart',
      '''
import 'package:internal_infrastructure/a.dart';
part 'page.g.dart';
''',
      [
        (
          "'package:internal_infrastructure/a.dart'",
          ['presentation', 'infrastructure'],
        ),
      ],
    );
  }
}

/// enhanced-parts（`part` ファイル内の `import` / `export`）の検査。
@reflectiveTest
class LayerImportRuleEnhancedPartsTest extends _LayerImportRuleTestBase {
  @override
  List<Feature> get experimentalFeatures => [
    ...super.experimentalFeatures,
    Feature.enhanced_parts,
  ];

  static const _infrastructure = "'package:internal_infrastructure/a.dart'";

  Future<void> test_partWithImport_isChecked() async {
    newFile('$_lib/presentation/page.dart', "$_header\npart 'page_part.dart';");
    await _assertLints(
      '$_lib/presentation/page_part.dart',
      '''
part of 'page.dart';
import $_infrastructure;
''',
      [
        (_infrastructure, ['presentation', 'infrastructure']),
      ],
    );
  }

  Future<void> test_excludedPart_isNotChecked_evenIfLibraryIsChecked() async {
    newFile('$_lib/presentation/page.dart', "$_header\npart 'page.g.dart';");
    await _assertLints(
      '$_lib/presentation/page.g.dart',
      '''
part of 'page.dart';
import $_infrastructure;
''',
    );
  }

  Future<void> test_libraryWithExcludedPart_isStillChecked() async {
    newFile(
      '$_lib/presentation/page.g.dart',
      "part of 'page.dart';\nimport $_infrastructure;",
    );
    await _assertLints(
      '$_lib/presentation/page.dart',
      '''
import $_infrastructure;
part 'page.g.dart';
''',
      [
        (_infrastructure, ['presentation', 'infrastructure']),
      ],
    );
  }

  Future<void> test_checkedPart_isChecked_evenIfLibraryIsExcluded() async {
    newFile(
      '$_lib/presentation/page.g.dart',
      "$_header\npart 'page_part.dart';",
    );
    await _assertLints(
      '$_lib/presentation/page_part.dart',
      '''
part of 'page.g.dart';
import $_infrastructure;
''',
      [
        (_infrastructure, ['presentation', 'infrastructure']),
      ],
    );
  }

  Future<void> test_unregisteredPart_isReportedOncePerPartFile() async {
    newFile(
      '$_lib/presentation/page.dart',
      "$_header\npart '../unlisted/part.dart';",
    );
    await _assertLints(
      '$_lib/unlisted/part.dart',
      '''
part of '../presentation/page.dart';
import 'package:internal_domain_model/a.dart';
import $_infrastructure;
''',
      [
        (
          "'package:internal_domain_model/a.dart'",
          ['package:test/unlisted/part.dart', '登録されていません'],
        ),
      ],
    );
  }

  Future<void> test_libraryAndUnregisteredPart_reportIndependently() async {
    newFile('$_lib/unlisted/part.dart', '''
part of '../presentation/page.dart';
import 'package:internal_domain_model/a.dart';
''');
    await _assertLints(
      '$_lib/presentation/page.dart',
      '''
import $_infrastructure;
part '../unlisted/part.dart';
''',
      [
        (_infrastructure, ['presentation', 'infrastructure']),
      ],
    );
  }
}
