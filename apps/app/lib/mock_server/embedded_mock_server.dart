// モックサーバーは、組み込みを有効にしないビルドに含めない。
// このファイルは `embedMockServer` で守った箇所からのみ参照されるため、
// 無効のビルドでは tree shaking によって除外される。

import 'dart:io';

import 'package:flutter/widgets.dart';
import 'package:flutter_app/mock_server/embedded_mock_spec.g.dart';
import 'package:internal_mock_server/internal_mock_server.dart';
import 'package:internal_shared/logger.dart';
import 'package:shelf/shelf.dart';
import 'package:shelf/shelf_io.dart' as shelf_io;

/// 仕様書の example を返す、アプリの中で動くモックサーバー。
///
/// 端末の外からつながらないよう、`127.0.0.1` で待ち受ける。ポートは、手元の
/// モックサーバーやほかのシミュレーターとぶつからないよう、OS に選ばせる。
///
/// 組み込みを有効にしないビルドに含めないため、必ず `embedMockServer` で守って
/// 呼び出すこと。
final class EmbeddedMockServer {
  new _(this._handler, this._server, this.url);

  /// モックサーバーを起動する。
  ///
  /// [spec] を省くと、`mise run gen` で生成した仕様書を使う。
  ///
  /// iOS では、一時停止中に待ち受けのソケットが回収されることがあるため、
  /// バックグラウンドに入るときに閉じ、戻るときに同じポートで開き直す。
  static Future<EmbeddedMockServer> start({
    String spec = embeddedMockSpec,
  }) async {
    final document = OpenApiDocument.parse(spec);
    final handler = mountAtBasePath(
      document.basePath,
      createMockHandler(document, settings: MockSettings()),
    );
    final server = await shelf_io.serve(
      handler,
      InternetAddress.loopbackIPv4,
      0,
    );
    final mockServer = EmbeddedMockServer._(
      handler,
      server,
      'http://${server.address.host}:${server.port}${document.basePath}',
    );
    if (Platform.isIOS) {
      AppLifecycleListener(
        onPause: mockServer.pause,
        onRestart: mockServer.resume,
      );
    }
    return mockServer;
  }

  final Handler _handler;

  HttpServer? _server;

  /// 閉じる処理と開き直す処理を、呼ばれた順に実行する。
  Future<void> _pending = Future.value();

  /// モックサーバーの URL。開き直しても変わらない。
  final String url;

  /// 待ち受けをやめる。
  Future<void> pause() => _pending = _pending.then((_) async {
    final server = _server;
    _server = null;
    await server?.close(force: true);
  });

  /// [pause] したあと、同じポートで待ち受け直す。
  Future<void> resume() => _pending = _pending.then((_) async {
    if (_server != null) {
      return;
    }
    final port = Uri.parse(url).port;
    try {
      _server = await shelf_io.serve(
        _handler,
        InternetAddress.loopbackIPv4,
        port,
      );
    } on SocketException catch (e, stackTrace) {
      logger.severe(
        'モックサーバーをポート $port で開き直せません。アプリを再起動してください。',
        error: e,
        stackTrace: stackTrace,
      );
    }
  });
}
