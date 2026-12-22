# 文書ツールの Python 実行環境

`mise run docs:setup` は、`mise` で固定した Python で `.doc-link/local/venv` に仮想環境を作り、`pip --require-hashes` で `.doc-link/requirements.txt` の wheel を検証・導入する。`doc-dlid` は仮想環境の Python（Windows は `Scripts/python.exe`、macOS・Linux は `bin/python`）で `-X utf8 .doc-link/scripts/docs.py` を実行する。`uv` の導入や仮想環境の有効化は不要。

文書配置の解決だけを行う `doc-resolve-dir` は、`mise` の Python で `.doc-link/scripts/resolve_doc_structure.py` を実行する。文書ツール用の仮想環境は不要。
