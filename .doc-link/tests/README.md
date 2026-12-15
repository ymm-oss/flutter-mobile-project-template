# 文書 CLI の E2E テスト

リポジトリルートで実行する。

```sh
mise run docs:test
```

`.doc-link/local/tests/` に作る一時 Git リポジトリで公開入口 `docs.py` を実行する。整形付き構築のテストでは実際に `dprint` を起動する。初回は dprint のプラグイン取得にネットワーク接続が必要となる。

テスト中の doc-db は `127.0.0.1` の動的ポートで待ち受ける MCP テストダブルであり、実 DB・外部 Embedding・アカウントを使わない。ToC の Agent 応答は worker CLI に固定値を渡して再現するため、AI クライアント上での Agent 起動自体はこのテストの対象外。
