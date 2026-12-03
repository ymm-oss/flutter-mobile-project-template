import 'package:yaml/yaml.dart';

/// 図での見た目と意味を分ける、レイヤーの種類です。
enum LayerKind {
  /// アプリ内のディレクトリ。
  directory,

  /// パッケージ。
  package,

  /// 使わないプロジェクトもあるパッケージ。
  optional;

  static LayerKind? parse(String name) {
    for (final kind in values) {
      if (kind.name == name) {
        return kind;
      }
    }
    return null;
  }
}

/// 図の subgraph にあたる、レイヤーのまとまりです。
final class LayerGroup {
  const new({required this.id, required this.label});

  final String id;
  final String label;
}

/// `layers.yaml` の `layers` の 1 要素です。
final class Layer {
  const new({
    required this.id,
    required this.patterns,
    required this.kind,
    required this.label,
    required this.diagram,
    required this.accessibleFromAll,
    required this.allowAll,
    required this.allow,
    this.groupId,
  });

  /// 一意な識別子。
  final String id;

  /// このレイヤーに属する `package:` URI のパターン。
  final List<String> patterns;

  final LayerKind kind;

  /// 属する [LayerGroup] の `id`。`diagram` が `false` のときは `null` でもよい。
  final String? groupId;

  /// 図に表示するラベル。
  final String label;

  /// 図に描くか。
  final bool diagram;

  /// `accessible_from_all` ではないすべてのレイヤーから、`allow` なしで参照できるか。
  final bool accessibleFromAll;

  /// 他のすべてのレイヤーへの依存を許可するか。
  final bool allowAll;

  /// 依存を許可するレイヤーの `id`。
  final List<String> allow;

  @override
  String toString() => 'Layer($id)';
}

/// `layers.yaml` の内容です。
///
/// 次の 3 つを担当します。
/// - 読み込みと検証。不正な内容は、原因が分かる [FormatException] にする。
/// - `package:` URI から [Layer] への解決（最長一致）。
/// - `exclude` の glob の判定。
final class LayerConfig {
  new _({
    required this.exclude,
    required this.groups,
    required this.layers,
  }) : _excludeMatchers = [for (final glob in exclude) globToRegExp(glob)],
       _layersById = {for (final layer in layers) layer.id: layer} {
    final patterns = <_CompiledPattern>[];
    for (final layer in layers) {
      for (final pattern in layer.patterns) {
        patterns.add(_CompiledPattern.compile(layer, pattern));
      }
    }
    _patterns = patterns;
  }

  /// `layers.yaml` の文字列を読み込む。
  ///
  /// 不正な内容のときは、[FormatException] を投げる。
  /// [sourceName] はエラーメッセージに付ける名前で、通常は `layers.yaml` のパス。
  factory parse(String source, {String sourceName = 'layers.yaml'}) {
    final Object? root;
    try {
      root = loadYaml(source);
    } on YamlException catch (e) {
      throw FormatException('$sourceName の YAML が不正です: ${e.message}');
    }
    return _parse(root, sourceName);
  }

  /// 検査しないファイルの glob。`layers.yaml` からの相対パス（区切りは `/`）に対して判定する。
  final List<String> exclude;

  final List<LayerGroup> groups;

  final List<Layer> layers;

  final List<RegExp> _excludeMatchers;
  final Map<String, Layer> _layersById;
  late final List<_CompiledPattern> _patterns;

  /// `id` からレイヤーを探す。なければ `null`。
  Layer? layerById(String id) => _layersById[id];

  /// `layers.yaml` からの相対パス [relativePath]（区切りは `/`）が `exclude` に該当するか。
  bool isExcluded(String relativePath) {
    final normalized = _normalizeSeparators(relativePath);
    return _excludeMatchers.any((matcher) => matcher.hasMatch(normalized));
  }

  /// `package:` URI [uri] が属するレイヤーを、最長一致で解決する。どれにも属さなければ `null`。
  ///
  /// 優先順位は次のとおり。
  /// 1. ファイルの完全一致（`/` で終わらず、ワイルドカードを含まないパターン）
  /// 2. ディレクトリのプレフィックス一致（`/` で終わり、ワイルドカードを含まないパターン）。長いほうが優先
  /// 3. ワイルドカードの一致。ワイルドカード以外の文字が長いほうが優先
  Layer? resolveLayer(String uri) {
    _CompiledPattern? best;
    for (final pattern in _patterns) {
      if (!pattern.matches(uri)) {
        continue;
      }
      if (best == null || pattern.compareTo(best) > 0) {
        best = pattern;
      }
    }
    return best?.layer;
  }

  /// `layers.yaml` に書かれたパターンのどれかが [packageName] のパッケージを指しているか。
  bool isRegisteredPackage(String packageName) =>
      _patterns.any((pattern) => pattern.matchesPackageName(packageName));

  /// [from] から [to] への依存が許可されているか。
  ///
  /// 同じレイヤー内は常に許可する。それ以外は次のどれかのときだけ許可する。
  /// - [from] が `allow_all` である
  /// - [from] の `allow` に [to] がある
  /// - [to] が `accessible_from_all` で、[from] は `accessible_from_all` ではない
  bool isAllowed(Layer from, Layer to) {
    if (from.id == to.id || from.allowAll) {
      return true;
    }
    if (from.allow.contains(to.id)) {
      return true;
    }
    return to.accessibleFromAll && !from.accessibleFromAll;
  }
}

const _rootKeys = {'exclude', 'groups', 'layers'};
const _groupKeys = {'id', 'label'};
const _layerKeys = {
  'id',
  'match',
  'kind',
  'group',
  'label',
  'diagram',
  'accessible_from_all',
  'allow_all',
  'allow',
};

LayerConfig _parse(Object? root, String sourceName) {
  FormatException error(String message) =>
      FormatException('$sourceName: $message');

  if (root is! YamlMap) {
    throw error('トップレベルはマップ（exclude, groups, layers）で書いてください。');
  }
  _checkKeys(root, _rootKeys, 'トップレベル', error);

  final exclude = _readStringList(root['exclude'], 'exclude', error);

  final groups = <LayerGroup>[];
  final groupIds = <String>{};
  final rawGroups = _readList(root['groups'], 'groups', error);
  for (var i = 0; i < rawGroups.length; i++) {
    final where = 'groups[$i]';
    final raw = rawGroups[i];
    if (raw is! YamlMap) {
      throw error('$where はマップ（id, label）で書いてください。');
    }
    _checkKeys(raw, _groupKeys, where, error);
    final id = _readRequiredString(raw, 'id', where, error);
    final label = _readRequiredString(raw, 'label', where, error);
    if (!groupIds.add(id)) {
      throw error('groups の id "$id" が重複しています。');
    }
    groups.add(LayerGroup(id: id, label: label));
  }

  final rawLayers = root['layers'];
  if (rawLayers == null) {
    throw error('layers がありません。');
  }
  final layerList = _readList(rawLayers, 'layers', error);
  if (layerList.isEmpty) {
    throw error('layers が空です。');
  }

  // allow の参照先を検証するため、先にすべての id を集める。
  final layerIds = <String>{};
  for (var i = 0; i < layerList.length; i++) {
    final raw = layerList[i];
    if (raw is! YamlMap) {
      throw error('layers[$i] はマップで書いてください。');
    }
    final id = _readRequiredString(raw, 'id', 'layers[$i]', error);
    if (!layerIds.add(id)) {
      throw error('layers の id "$id" が重複しています。');
    }
  }

  final layers = <Layer>[];
  final patternOwners = <String, String>{};
  for (var i = 0; i < layerList.length; i++) {
    final raw = layerList[i]! as YamlMap;
    final id = raw['id'] as String;
    final where = 'layers[$i] (id: $id)';
    _checkKeys(raw, _layerKeys, where, error);

    final match = _readStringList(raw['match'], '$where の match', error);
    if (match.isEmpty) {
      throw error('$where の match が空です。`package:` URI のパターンを 1 つ以上書いてください。');
    }
    for (final pattern in match) {
      if (!_patternFormat.hasMatch(pattern)) {
        throw error(
          '$where の match "$pattern" は '
          '`package:<パッケージ名>/<パス>` の形式で書いてください。',
        );
      }
      final owner = patternOwners[pattern];
      if (owner != null) {
        throw error('match "$pattern" が "$owner" と "$id" で重複しています。');
      }
      patternOwners[pattern] = id;
    }

    final kindName = _readRequiredString(raw, 'kind', where, error);
    final kind = LayerKind.parse(kindName);
    if (kind == null) {
      throw error(
        '$where の kind "$kindName" は不正です。'
        '${LayerKind.values.map((kind) => kind.name).join(' | ')} のどれかにしてください。',
      );
    }

    final diagram = _readBool(raw, 'diagram', where, error, defaultValue: true);
    final accessibleFromAll = _readBool(
      raw,
      'accessible_from_all',
      where,
      error,
      defaultValue: false,
    );
    final allowAll = _readBool(
      raw,
      'allow_all',
      where,
      error,
      defaultValue: false,
    );
    if (accessibleFromAll && allowAll) {
      throw error('$where は accessible_from_all と allow_all を同時に true にできません。');
    }

    final groupValue = raw['group'];
    String? groupId;
    if (groupValue != null) {
      if (groupValue is! String || groupValue.isEmpty) {
        throw error('$where の group は文字列で書いてください。');
      }
      if (!groupIds.contains(groupValue)) {
        throw error('$where の group "$groupValue" は groups に定義されていません。');
      }
      groupId = groupValue;
    } else if (diagram) {
      throw error(
        '$where は図に描くため、group が必要です。図に描かないなら diagram: false にしてください。',
      );
    }

    final labelValue = raw['label'];
    if (labelValue != null && (labelValue is! String || labelValue.isEmpty)) {
      throw error('$where の label は空でない文字列で書いてください。');
    }

    final allow = _readStringList(raw['allow'], '$where の allow', error);
    for (final target in allow) {
      if (!layerIds.contains(target)) {
        throw error('$where の allow "$target" は layers に定義されていません。');
      }
    }

    layers.add(
      Layer(
        id: id,
        patterns: match,
        kind: kind,
        groupId: groupId,
        label: labelValue as String? ?? id,
        diagram: diagram,
        accessibleFromAll: accessibleFromAll,
        allowAll: allowAll,
        allow: allow,
      ),
    );
  }

  return LayerConfig._(
    exclude: List.unmodifiable(exclude),
    groups: List.unmodifiable(groups),
    layers: List.unmodifiable(layers),
  );
}

final _patternFormat = RegExp(r'^package:[^/\s]+/\S*$');

void _checkKeys(
  YamlMap map,
  Set<String> allowed,
  String where,
  FormatException Function(String) error,
) {
  for (final key in map.keys) {
    if (key is! String || !allowed.contains(key)) {
      final keys = allowed.join(', ');
      throw error('$where に未知のキー "$key" があります。使えるキー: $keys');
    }
  }
}

List<Object?> _readList(
  Object? value,
  String name,
  FormatException Function(String) error,
) {
  if (value == null) {
    return const [];
  }
  if (value is! YamlList) {
    throw error('$name はリストで書いてください。');
  }
  return value.toList();
}

List<String> _readStringList(
  Object? value,
  String name,
  FormatException Function(String) error,
) {
  final list = _readList(value, name, error);
  return [
    for (final item in list)
      if (item is String && item.isNotEmpty)
        item
      else
        throw error('$name は空でない文字列のリストで書いてください。'),
  ];
}

String _readRequiredString(
  YamlMap map,
  String key,
  String where,
  FormatException Function(String) error,
) {
  final value = map[key];
  if (value is! String || value.isEmpty) {
    throw error('$where の $key は空でない文字列で必ず書いてください。');
  }
  return value;
}

bool _readBool(
  YamlMap map,
  String key,
  String where,
  FormatException Function(String) error, {
  required bool defaultValue,
}) {
  final value = map[key];
  if (value == null) {
    return defaultValue;
  }
  if (value is! bool) {
    throw error('$where の $key は true か false で書いてください。');
  }
  return value;
}

String _normalizeSeparators(String path) => path.replaceAll(r'\', '/');

/// glob を、パス全体に一致する正規表現に変換する。パスの区切りは常に `/` として扱う。
///
/// - `**/`: 0 個以上のディレクトリ
/// - `**`: 区切りも含む任意の文字列
/// - `*`: 区切り以外の任意の文字列
/// - `?`: 区切り以外の 1 文字
RegExp globToRegExp(String glob) => RegExp('^${_globBody(glob)}\$');

String _globBody(String glob) {
  final buffer = StringBuffer();
  var i = 0;
  while (i < glob.length) {
    final char = glob[i];
    if (char == '*') {
      if (i + 1 < glob.length && glob[i + 1] == '*') {
        if (i + 2 < glob.length && glob[i + 2] == '/') {
          buffer.write('(?:.*/)?');
          i += 3;
        } else {
          buffer.write('.*');
          i += 2;
        }
      } else {
        buffer.write('[^/]*');
        i++;
      }
    } else if (char == '?') {
      buffer.write('[^/]');
      i++;
    } else {
      buffer.write(RegExp.escape(char));
      i++;
    }
  }
  return buffer.toString();
}

/// `layers.yaml` の `match` を、解決用にコンパイルしたもの。
final class _CompiledPattern implements Comparable<_CompiledPattern> {
  new _({
    required this.layer,
    required this.tier,
    required this.specificity,
    required this.uriMatcher,
    required this.nameMatcher,
  });

  factory compile(Layer layer, String pattern) {
    final hasWildcard = pattern.contains('*') || pattern.contains('?');
    final isDirectory = pattern.endsWith('/');
    // `package:foo/bar/` の `foo`（パッケージ名）の部分。
    final name = pattern.substring('package:'.length, pattern.indexOf('/'));
    final nameMatcher = RegExp('^${_globBody(name)}\$');

    if (hasWildcard) {
      final body = _globBody(pattern);
      return _CompiledPattern._(
        layer: layer,
        tier: 1,
        specificity: pattern.replaceAll(RegExp('[*?]'), '').length,
        uriMatcher: RegExp(isDirectory ? '^$body' : '^$body\$'),
        nameMatcher: nameMatcher,
      );
    }
    final literal = RegExp(
      '^${RegExp.escape(pattern)}${isDirectory ? '' : r'$'}',
    );
    return _CompiledPattern._(
      layer: layer,
      tier: isDirectory ? 2 : 3,
      specificity: pattern.length,
      uriMatcher: literal,
      nameMatcher: nameMatcher,
    );
  }

  final Layer layer;

  /// 3: ファイル完全一致、2: ディレクトリプレフィックス、1: ワイルドカード。
  final int tier;

  /// 同じ [tier] の中での優先度。大きいほど具体的。
  final int specificity;

  final RegExp uriMatcher;
  final RegExp nameMatcher;

  bool matches(String uri) => uriMatcher.hasMatch(uri);

  bool matchesPackageName(String name) => nameMatcher.hasMatch(name);

  @override
  int compareTo(_CompiledPattern other) {
    if (tier != other.tier) {
      return tier.compareTo(other.tier);
    }
    return specificity.compareTo(other.specificity);
  }
}
