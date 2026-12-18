"""mise が選んだ Python から作業ツリー専用の venv を構成する。"""

import hashlib
import os
from pathlib import Path
import subprocess
import sys

from run_python import ROOT, STATE, VENV, PYTHON

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from doc_link.file_lock import file_lock

REQUIREMENTS = ROOT / ".doc-link/requirements.txt"


def main() -> None:
    os.umask(0o077)
    with file_lock(STATE / "venv.lock"):
        stamp = VENV / ".requirements.sha256"
        desired = hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()
        current_python = None
        if PYTHON.is_file():
            probe = subprocess.run(
                [PYTHON, "-I", "-c", "import sys; print(sys._base_executable)"],
                capture_output=True,
                text=True,
            )
            if probe.returncode == 0:
                current_python = Path(probe.stdout.strip()).resolve()
        if (
            current_python == Path(sys.executable).resolve()
            and stamp.is_file()
            and stamp.read_text(encoding="ascii").strip() == desired
        ):
            return
        subprocess.run([sys.executable, "-I", "-m", "venv", "--clear", VENV], check=True)
        subprocess.run(
            [
                PYTHON, "-Im", "pip", "--isolated", "install",
                "--disable-pip-version-check", "--require-hashes",
                "--only-binary=:all:",
                "-r", REQUIREMENTS,
            ],
            check=True,
        )
        stamp.write_text(f"{desired}\n", encoding="ascii")


if __name__ == "__main__":
    main()
