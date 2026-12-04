# 文書ツールの Python 実行環境

`mise run docs:setup` は、ロック済みの Python 3.15.2 で `.doc-link/local/venv` を作り、`pip --require-hashes` で `.doc-link/requirements.txt` の wheel を検証・導入する。スキルは venv の Python（Windows は `Scripts/python.exe`、macOS・Linux は `bin/python`）で `-X utf8 .doc-link/scripts/docs.py` を実行する。`uv` や venv の有効化は不要。
