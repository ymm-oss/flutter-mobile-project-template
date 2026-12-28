import 'package:analyzer/file_system/file_system.dart';
import 'package:layer_lint/src/layer_config.dart';
import 'package:path/path.dart' as p;
import 'package:yaml/yaml.dart';

/// `layers.yaml` とルートの `pubspec.yaml` から読み込んだ検査環境。
final class LayerEnvironment {
  new({
    required this.configPath,
    required this.rootPath,
    required this.pathContext,
    required this.config,
    required this.configError,
    required this.workspacePackages,
  });

  final String configPath;
  final String rootPath;
  final p.Context pathContext;
  final LayerConfig? config;
  final String? configError;

  /// ルートの `pubspec.yaml` の `workspace:` にあるパッケージ名。`workspace:` がないときは `null`。
  final Set<String>? workspacePackages;

  /// [filePath] の、[rootPath] からの相対パス（区切りは `/`）。
  /// [rootPath] の外にあるときは `null`。
  String? relativePath(String filePath) {
    if (!pathContext.isWithin(rootPath, filePath)) {
      return null;
    }
    final relative = pathContext.relative(filePath, from: rootPath);
    return p.posix.joinAll(pathContext.split(relative));
  }

  /// [packageName] が、このワークスペースの内部パッケージか。
  ///
  /// 内部パッケージは、次の 3 つの和集合である。
  /// - ルートの `workspace:` のメンバー
  /// - `layers.yaml` に登録されたパッケージ
  /// - [currentPackage]（解析中のパッケージ）。ただしルートに `workspace:` がないときだけ
  ///
  /// `package:flutter/...` のような外部パッケージは含まない。
  bool isInternalPackage(String packageName, {String? currentPackage}) {
    final workspace = workspacePackages;
    if (workspace != null && workspace.contains(packageName)) {
      return true;
    }
    if (config?.isRegisteredPackage(packageName) ?? false) {
      return true;
    }
    return workspace == null && currentPackage == packageName;
  }
}

/// `pubspec.yaml` から読み取った情報。
final class PubspecInfo {
  const new({required this.name, required this.workspace});

  final String? name;
  final List<String>? workspace;
}

/// [LayerEnvironment] を読み込んでキャッシュする。
///
/// ファイルごとに更新時刻を確かめて変わったときだけ読み直す。
/// 親ディレクトリの探索結果もディレクトリごとにキャッシュし、見つかったファイルが消えたら破棄、
/// 見つからなかった結果はキャッシュしない。より近いファイルの新規作成は [searchTtl] 経過後に再探索する。
final class LayerConfigLoader {
  new({
    this.searchTtl = const Duration(seconds: 5),
    DateTime Function()? now,
  }) : _now = now ?? DateTime.now;

  /// 親ディレクトリで見つかったファイルより近い位置の再探索を省く期間。
  final Duration searchTtl;

  final DateTime Function() _now;

  // 同じパスでもファイルシステムが違えば別物なので、ResourceProvider ごとに持つ。
  final _caches = Expando<_ProviderCache>();

  /// [filePath] から親ディレクトリをたどり、最初に見つかった `layers.yaml` の [LayerEnvironment] を返す。
  /// `.git`（ファイルまたはディレクトリ）がある階層を越えて親へはさかのぼらない。見つからなければ `null`。
  LayerEnvironment? findEnvironment(
    ResourceProvider provider,
    String filePath,
  ) {
    final candidate = _findUp(
      provider,
      _cacheFor(provider).layersSearch,
      filePath,
    );
    return candidate == null ? null : _environment(provider, candidate);
  }

  /// [filePath] を含む最も近い `pubspec.yaml` の、ディレクトリと内容。なければ `null`。
  ({String directory, PubspecInfo info})? findPackage(
    ResourceProvider provider,
    String filePath,
  ) {
    final pubspec = _findUp(
      provider,
      _cacheFor(provider).pubspecSearch,
      filePath,
    );
    if (pubspec == null) {
      return null;
    }
    return (
      directory: provider.pathContext.dirname(pubspec.path),
      info: _pubspec(provider, pubspec),
    );
  }

  /// [filePath] のディレクトリから親へたどり、最初に見つかった [search] の名前のファイル。なければ `null`。
  ///
  /// `.git`（ファイルまたはディレクトリ）があるディレクトリをリポジトリ境界とみなし、
  /// そのディレクトリで見つからなければそれ以上親へはさかのぼらない。
  File? _findUp(
    ResourceProvider provider,
    _AncestorSearch search,
    String filePath,
  ) {
    final context = provider.pathContext;
    final now = _now();
    final visited = <String>[];
    var directory = context.dirname(filePath);
    while (true) {
      final entry = search.entries[directory];
      if (entry != null) {
        final file = provider.getFile(entry.path);
        // そのディレクトリ自身のファイルなら無期限、親のファイルは searchTtl の間だけ信頼する。
        final isHome = context.dirname(entry.path) == directory;
        final trusted = isHome || now.difference(entry.checkedAt) < searchTtl;
        if (trusted && file.exists) {
          search.record(visited, file.path, isHome ? now : entry.checkedAt);
          return file;
        }
        search.entries.remove(directory);
      }

      final candidate = provider.getFile(context.join(directory, search.name));
      if (candidate.exists) {
        search.record([...visited, directory], candidate.path, now);
        return candidate;
      }
      if (_isRepositoryBoundary(provider, directory)) {
        return null;
      }
      visited.add(directory);

      final parent = context.dirname(directory);
      if (parent == directory) {
        return null;
      }
      directory = parent;
    }
  }

  /// [directory] に `.git`（通常リポジトリではディレクトリ、git worktree ではファイル）があるか。
  bool _isRepositoryBoundary(ResourceProvider provider, String directory) =>
      provider.getResource(provider.pathContext.join(directory, '.git')).exists;

  _ProviderCache _cacheFor(ResourceProvider provider) =>
      _caches[provider] ??= _ProviderCache();

  LayerEnvironment _environment(ResourceProvider provider, File configFile) {
    final cache = _cacheFor(provider);
    final context = provider.pathContext;
    final rootPath = context.dirname(configFile.path);
    final rootPubspec = provider.getFile(
      context.join(rootPath, 'pubspec.yaml'),
    );

    final configStamp = _stamp(configFile);
    final pubspecStamp = _stamp(rootPubspec);
    final cached = cache.environments[configFile.path];
    if (cached != null &&
        cached.configStamp == configStamp &&
        cached.pubspecStamp == pubspecStamp) {
      return cached.environment;
    }

    LayerConfig? config;
    String? configError;
    try {
      config = LayerConfig.parse(
        configFile.readAsStringSync(),
        sourceName: configFile.path,
      );
    } on FormatException catch (e) {
      configError = e.message;
    } on FileSystemException catch (e) {
      configError = '${configFile.path} を読み込めません: ${e.message}';
    }

    final environment = LayerEnvironment(
      configPath: configFile.path,
      rootPath: rootPath,
      pathContext: context,
      config: config,
      configError: configError,
      workspacePackages: _workspacePackages(provider, rootPath, rootPubspec),
    );
    cache.environments[configFile.path] = _EnvironmentEntry(
      configStamp: configStamp,
      pubspecStamp: pubspecStamp,
      environment: environment,
    );
    return environment;
  }

  Set<String>? _workspacePackages(
    ResourceProvider provider,
    String rootPath,
    File rootPubspec,
  ) {
    if (!rootPubspec.exists) {
      return null;
    }
    final workspace = _pubspec(provider, rootPubspec).workspace;
    if (workspace == null) {
      return null;
    }
    final context = provider.pathContext;
    final names = <String>{};
    for (final entry in workspace) {
      for (final directory in _expandWorkspaceEntry(
        provider,
        rootPath,
        entry,
      )) {
        final pubspec = provider.getFile(
          context.join(directory, 'pubspec.yaml'),
        );
        if (!pubspec.exists) {
          continue;
        }
        final name = _pubspec(provider, pubspec).name;
        if (name != null) {
          names.add(name);
        }
      }
    }
    return names;
  }

  /// `workspace:` のエントリ（`*` や `?` を含んでもよい）を、ディレクトリのパスに展開する。
  List<String> _expandWorkspaceEntry(
    ResourceProvider provider,
    String rootPath,
    String entry,
  ) {
    final context = provider.pathContext;
    var directories = [rootPath];
    for (final segment in p.posix.split(entry)) {
      if (segment == '.') {
        continue;
      }
      if (!segment.contains('*') && !segment.contains('?')) {
        directories = [
          for (final directory in directories)
            context.normalize(context.join(directory, segment)),
        ];
        continue;
      }
      final matcher = globToRegExp(segment);
      final next = <String>[];
      for (final directory in directories) {
        final folder = provider.getFolder(directory);
        if (!folder.exists) {
          continue;
        }
        for (final child in folder.getChildren().whereType<Folder>()) {
          if (matcher.hasMatch(child.shortName)) {
            next.add(child.path);
          }
        }
      }
      directories = next;
    }
    return directories;
  }

  PubspecInfo _pubspec(ResourceProvider provider, File file) {
    final cache = _cacheFor(provider);
    final stamp = _stamp(file);
    final cached = cache.pubspecs[file.path];
    if (cached != null && cached.stamp == stamp) {
      return cached.info;
    }
    final info = _readPubspec(file);
    cache.pubspecs[file.path] = _PubspecEntry(stamp: stamp, info: info);
    return info;
  }

  PubspecInfo _readPubspec(File file) {
    try {
      final yaml = loadYaml(file.readAsStringSync());
      if (yaml is! YamlMap) {
        return const PubspecInfo(name: null, workspace: null);
      }
      final name = yaml['name'];
      final workspace = yaml['workspace'];
      return PubspecInfo(
        name: name is String ? name : null,
        workspace: workspace is YamlList
            ? [
                for (final item in workspace)
                  if (item is String) item,
              ]
            : null,
      );
    } on YamlException {
      return const PubspecInfo(name: null, workspace: null);
    } on FileSystemException {
      return const PubspecInfo(name: null, workspace: null);
    }
  }

  /// ファイルの更新時刻。読めないときは `-1`。
  int _stamp(File file) {
    try {
      return file.modificationStamp;
    } on FileSystemException {
      return -1;
    }
  }
}

final class _ProviderCache {
  final Map<String, _EnvironmentEntry> environments = {};
  final Map<String, _PubspecEntry> pubspecs = {};
  final layersSearch = _AncestorSearch('layers.yaml');
  final pubspecSearch = _AncestorSearch('pubspec.yaml');
}

final class _AncestorSearch {
  new(this.name);

  final String name;
  final Map<String, _SearchEntry> entries = {};

  void record(Iterable<String> directories, String path, DateTime checkedAt) {
    final entry = _SearchEntry(path: path, checkedAt: checkedAt);
    for (final directory in directories) {
      entries[directory] = entry;
    }
  }
}

final class _SearchEntry {
  const new({required this.path, required this.checkedAt});

  final String path;

  /// より近いディレクトリにファイルがないことを最後に確かめた時刻。
  final DateTime checkedAt;
}

final class _EnvironmentEntry {
  const new({
    required this.configStamp,
    required this.pubspecStamp,
    required this.environment,
  });

  final int configStamp;
  final int pubspecStamp;
  final LayerEnvironment environment;
}

final class _PubspecEntry {
  const new({required this.stamp, required this.info});

  final int stamp;
  final PubspecInfo info;
}
