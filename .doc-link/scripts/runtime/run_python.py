"""作業ツリーの仮想環境で、指定された Python スクリプトやモジュールを実行する。"""

import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
STATE = ROOT / ".doc-link/local"
VENV = STATE / "venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def main() -> int:
    if not PYTHON.is_file():
        print("先に mise run docs:setup を実行してください", file=sys.stderr)
        return 1
    return subprocess.call([PYTHON, *sys.argv[1:]], env={**os.environ, "PYTHONUTF8": "1"})


if __name__ == "__main__":
    raise SystemExit(main())
