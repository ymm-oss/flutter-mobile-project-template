# 文書 CLI の E2E テスト

リポジトリルートで実行する。

```sh
mise run docs:setup
.doc-link/local/venv/bin/python -B -m unittest discover -s .doc-link/tests -v
```

`.doc-link/local/tests/` に作る一時 Git リポジトリで公開入口 `docs.py` を実行する。テスト中の doc-db は `127.0.0.1` の動的ポートで待ち受ける MCP テストダブルであり、実 DB・外部 Embedding・アカウントを使わない。ToC の Agent 応答は worker CLI に固定値を渡して再現するため、Claude Code 上での Agent 起動自体はこのテストの対象外。
