import 'package:analyzer/analysis_rule/analysis_rule.dart';
import 'package:analyzer/analysis_rule/rule_context.dart';
import 'package:analyzer/analysis_rule/rule_visitor_registry.dart';
import 'package:analyzer/dart/ast/ast.dart';
import 'package:analyzer/dart/ast/visitor.dart';
import 'package:analyzer/error/error.dart';
import 'package:analyzer/file_system/file_system.dart';
import 'package:layer_lint/src/layer_config.dart';
import 'package:layer_lint/src/layer_config_loader.dart';

/// `import` / `export` が `layers.yaml` で許可された依存方向かを検査する。
class LayerImportRule extends AnalysisRule {
  new()
    : super(
        name: code.lowerCaseName,
        description: 'layers.yaml のレイヤーの依存方向に反する import / export を検出する。',
      );

  static const code = LintCode(
    'layer_import',
    '{0}',
    correctionMessage: '{1}',
  );

  final _loader = LayerConfigLoader();

  @override
  DiagnosticCode get diagnosticCode => code;

  @override
  void registerNodeProcessors(
    RuleVisitorRegistry registry,
    RuleContext context,
  ) {
    // ライブラリごとに 1 回呼ばれ、本体と `part` で除外の可否が異なり得るため、
    // 全ユニットの検査要否を先に解決し、対象がなければ visitor を登録しない。
    final states = <String, _FileState>{};
    for (final unit in context.allUnits) {
      final state = _resolveFileState(_loader, context, unit.file);
      if (state != null) {
        states[unit.file.path] = state;
      }
    }
    if (states.isEmpty) {
      return;
    }
    final visitor = _Visitor(this, context, _loader, states);
    registry.addImportDirective(this, visitor);
    registry.addExportDirective(this, visitor);
  }
}

/// 検査するファイル。`bin/` 等では `baseUri`（ファイル本来の URI）と `uri`（`package:` URI）が異なる。
typedef _Source = ({Uri uri, Uri baseUri, String packageName});

/// 検査する依存先。`node` は診断を出す位置。
typedef _Target = ({AstNode node, Uri uri});

/// 検査が要るファイルの解決済み情報。検査対象外ファイルは持たない。
sealed class _FileState;

/// ファイル単位の問題（設定の不備、ファイルが未登録）。最初のディレクティブに 1 回だけ診断を出す。
final class _FileProblem extends _FileState {
  new({required this.problem, required this.correction});

  final String problem;
  final String correction;

  var _reported = false;

  bool takeTurnToReport() {
    if (_reported) {
      return false;
    }
    _reported = true;
    return true;
  }
}

final class _CheckedFile extends _FileState {
  new({
    required this.provider,
    required this.environment,
    required this.config,
    required this.source,
    required this.sourceLayer,
  });

  final ResourceProvider provider;
  final LayerEnvironment environment;
  final LayerConfig config;
  final _Source source;
  final Layer sourceLayer;
}

/// [file] の検査の要否と、検査に必要な情報を解決する。検査が要らなければ `null`。
_FileState? _resolveFileState(
  LayerConfigLoader loader,
  RuleContext context,
  File file,
) {
  final provider = file.provider;
  final environment = loader.findEnvironment(provider, file.path);
  if (environment == null) {
    // plugin が有効なこと自体を検査する意思とみなす。ただし、パッケージに属さないファイルは
    // どのワークスペースの設定を探すべきか決められないため、何もしない。
    if (_resolveSource(loader, context, provider, file) == null) {
      return null;
    }
    return _FileProblem(
      problem: _missingConfigMessage,
      correction: _createConfigMessage,
    );
  }

  final config = environment.config;
  if (config == null) {
    return _FileProblem(
      problem: _configErrorMessage(environment),
      correction: _fixConfigMessage(environment),
    );
  }

  final relativePath = environment.relativePath(file.path);
  if (relativePath == null || config.isExcluded(relativePath)) {
    return null;
  }

  final source = _resolveSource(loader, context, provider, file);
  if (source == null ||
      !environment.isInternalPackage(
        source.packageName,
        currentPackage: source.packageName,
      )) {
    return null;
  }

  final sourceLayer = config.resolveLayer(source.uri.toString());
  if (sourceLayer == null) {
    return _FileProblem(
      problem: _unregisteredMessage('このファイル', source.uri),
      correction: _registerMessage(source.uri),
    );
  }
  return _CheckedFile(
    provider: provider,
    environment: environment,
    config: config,
    source: source,
    sourceLayer: sourceLayer,
  );
}

/// 検査するファイルのライブラリとしての URI。
///
/// `package:` URI を持つファイルはそれを使う。
/// `bin/` 配下のように持たないファイルは、`pubspec.yaml` の `name` から作る。
_Source? _resolveSource(
  LayerConfigLoader loader,
  RuleContext context,
  ResourceProvider provider,
  File file,
) {
  final libraryUri = context.libraryElement?.uri;
  if (libraryUri != null &&
      libraryUri.scheme == 'package' &&
      libraryUri.pathSegments.isNotEmpty &&
      file.path == context.definingUnit.file.path) {
    return (
      uri: libraryUri,
      baseUri: libraryUri,
      packageName: libraryUri.pathSegments.first,
    );
  }
  final uri = _packageUriOfFile(loader, provider, file.path);
  if (uri == null) {
    return null;
  }
  return (
    uri: uri,
    baseUri: provider.pathContext.toUri(file.path),
    packageName: uri.pathSegments.first,
  );
}

/// ファイルのパスを、所属するパッケージの `package:` URI にする。
///
/// `lib/` 配下は `lib/` からの相対パス、
/// それ以外（`bin/` など）はパッケージのルートからの相対パスにする。
Uri? _packageUriOfFile(
  LayerConfigLoader loader,
  ResourceProvider provider,
  String path,
) {
  final package = loader.findPackage(provider, path);
  final name = package?.info.name;
  if (package == null || name == null) {
    return null;
  }
  final pathContext = provider.pathContext;
  final libDirectory = pathContext.join(package.directory, 'lib');
  final base = pathContext.isWithin(libDirectory, path)
      ? libDirectory
      : package.directory;
  if (!pathContext.isWithin(base, path)) {
    return null;
  }
  final segments = pathContext.split(pathContext.relative(path, from: base));
  return Uri(scheme: 'package', pathSegments: [name, ...segments]);
}

class _Visitor extends SimpleAstVisitor<void> {
  new(this.rule, this.context, this.loader, this.states);

  final LayerImportRule rule;
  final RuleContext context;
  final LayerConfigLoader loader;
  final Map<String, _FileState> states;

  @override
  void visitImportDirective(ImportDirective node) => _check(node);

  @override
  void visitExportDirective(ExportDirective node) => _check(node);

  void _check(NamespaceDirective node) {
    final file = (context.currentUnit ?? context.definingUnit).file;
    switch (states[file.path]) {
      case null:
        return;
      case final _FileProblem problem:
        _reportFileProblem(node, problem);
      case final _CheckedFile checked:
        _checkTargets(node, checked);
    }
  }

  void _checkTargets(NamespaceDirective node, _CheckedFile file) {
    final config = file.config;
    final source = file.source;
    final sourceLayer = file.sourceLayer;
    for (final target in _targets(node, file.provider, source)) {
      final packageName = target.uri.pathSegments.first;
      if (!file.environment.isInternalPackage(
        packageName,
        currentPackage: source.packageName,
      )) {
        continue;
      }
      final targetLayer = config.resolveLayer(target.uri.toString());
      if (targetLayer == null) {
        rule.reportAtNode(
          target.node,
          arguments: [
            _unregisteredMessage('依存先', target.uri),
            _registerMessage(target.uri),
          ],
        );
      } else if (!config.isAllowed(sourceLayer, targetLayer)) {
        rule.reportAtNode(
          target.node,
          arguments: [
            _violationMessage(sourceLayer.id, targetLayer.id, target.uri),
            _fixViolationMessage(sourceLayer.id, targetLayer.id),
          ],
        );
      }
    }
  }

  void _reportFileProblem(NamespaceDirective node, _FileProblem problem) {
    if (!problem.takeTurnToReport()) {
      return;
    }
    rule.reportAtNode(
      node.uri,
      arguments: [problem.problem, problem.correction],
    );
  }

  /// ディレクティブが参照する依存先。条件付き import / export の代替 URI も含む。
  List<_Target> _targets(
    NamespaceDirective node,
    ResourceProvider provider,
    _Source source,
  ) {
    final targets = <_Target>[];
    final seen = <String>{};

    void add(AstNode reportNode, Uri? uri) {
      if (uri == null) {
        return;
      }
      if (seen.add('${reportNode.offset} $uri')) {
        targets.add((node: reportNode, uri: uri));
      }
    }

    final literals = <StringLiteral>[
      node.uri,
      for (final configuration in node.configurations) configuration.uri,
    ];
    for (final literal in literals) {
      final value = literal.stringValue;
      if (value != null) {
        add(literal, _toPackageUri(value, provider, source));
      }
    }
    return targets;
  }

  /// `import` / `export` の文字列 [value] を、`package:` URI にする。
  /// 検査対象外（`dart:` など）や、解決できないときは `null`。
  Uri? _toPackageUri(String value, ResourceProvider provider, _Source source) {
    final Uri parsed;
    try {
      parsed = Uri.parse(value);
    } on FormatException {
      return null;
    }
    if (parsed.hasScheme) {
      return _normalize(parsed, provider);
    }
    final resolved = source.baseUri.resolve(value);
    // package: URI の相対参照が、パッケージ名の位置までさかのぼることはできない。
    if (resolved.scheme == 'package' &&
        (resolved.pathSegments.isEmpty ||
            resolved.pathSegments.first != source.packageName)) {
      return null;
    }
    return _normalize(resolved, provider);
  }

  /// `package:` URI はそのまま、`file:` URI は所属するパッケージの `package:` URI にする。
  Uri? _normalize(Uri uri, ResourceProvider provider) {
    switch (uri.scheme) {
      case 'package':
        return uri.pathSegments.isEmpty ? null : uri;
      case 'file':
        return _packageUriOfFile(
          loader,
          provider,
          provider.pathContext.fromUri(uri),
        );
      default:
        return null;
    }
  }
}

String _violationMessage(String source, String target, Uri uri) =>
    'レイヤー「$source」からレイヤー「$target」への依存は'
    '許可されていません（$uri）。';

String _fixViolationMessage(String source, String target) =>
    '依存の向きを見直してください。設計として許可する場合は、合意したうえで layers.yaml '
    'の「$source」の allow に「$target」を追加してください。';

String _unregisteredMessage(String subject, Uri uri) =>
    '$subject（$uri）は内部パッケージのコードですが、'
    'layers.yaml のどのレイヤーにも登録されていません。';

String _registerMessage(Uri uri) =>
    'layers.yaml の layers に、$uri を含む match を追加してください。';

const _missingConfigMessage = 'layers.yaml が見つからないため、依存方向を検査できません。';

const _createConfigMessage =
    'ワークスペースのルートに layers.yaml '
    'を作成してください。レイヤーの検査を外す場合は、analysis_options.yaml の plugins '
    'から layer_lint も削除してください。';

String _configErrorMessage(LayerEnvironment environment) =>
    'layers.yaml の読み込みに失敗したため、依存方向を検査できません: '
    '${environment.configError}';

String _fixConfigMessage(LayerEnvironment environment) =>
    '${environment.configPath} の記述を修正してください。';
