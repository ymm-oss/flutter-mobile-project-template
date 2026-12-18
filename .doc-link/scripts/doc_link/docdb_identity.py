"""[doc-db]での識別（KEY と series）を決める共通モジュール。

同じ Git リモートを使う clone は KEY を共有し、series は現在のブランチ名で分離する。
リモートのないリポジトリにはローカル ID を割り当てる。
"""

import hashlib
import os
import re
import subprocess
import tempfile
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from . import state_store

KEY_PREFIX = "doc-link"
DIGEST_LENGTH = 24
NAME_LIMIT = 40
GIT_TIMEOUT_SECONDS = 5

_UNSAFE = re.compile(r"[^A-Za-z0-9_-]")


def run_git(arguments: list[str], cwd: Path):
    """git を実行し、`(終了コード, 標準出力)` を返す。実行できないときは `(None, "")`。テストが差し替える境界。"""
    try:
        completed = subprocess.run(
            ["git", *arguments],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None, ""
    return completed.returncode, completed.stdout


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:DIGEST_LENGTH]


def _safe(name: str) -> str:
    cleaned = _UNSAFE.sub("_", name)[:NAME_LIMIT]
    return cleaned or "project"


def _common_git_dir(root: Path, runner) -> Path | None:
    if not (root / ".git").exists():
        return None
    code, output = runner(["rev-parse", "--git-common-dir"], root)
    line = output.strip()
    if code != 0 or not line:
        raise ValueError("Git の共通ディレクトリを取得できません")
    path = Path(line)
    return (path if path.is_absolute() else root / path).resolve()


def _remote_identity(url: str, root: Path) -> tuple[str, str]:
    try:
        port = None
        if "://" in url:
            parts = urlsplit(url)
            host, path = parts.hostname, parts.path
            port = parts.port
            if port == {"https": 443, "http": 80, "ssh": 22, "git": 9418}.get(parts.scheme):
                port = None
            if parts.scheme != "file" and not host:
                raise ValueError
        elif match := re.fullmatch(r"(?:[^@/:]+@)?([^/:]+):(.+)", url):
            host, path = match.groups()
        else:
            host, path = None, url
    except ValueError:
        raise ValueError("Git リモートを正規化できません") from None
    path = path.strip("/").removesuffix(".git") if host else str((root / path).resolve())
    if not path:
        raise ValueError("Git リモートにリポジトリのパスがありません")
    host = (host or "").lower()
    if host == "github.com":
        path = path.lower()
    return _safe(Path(path).name), _digest(f"remote:{host}:{port or ''}/{path}")


def _local_identity(root: Path, common: Path | None) -> str:
    # リモートのない通常のリポジトリでは、連結 worktree も主 worktree の ID を共有する。
    owner = common.parent if common is not None and common.name == ".git" else root
    path = owner / ".doc-link/local/project-id"
    if not path.is_file():
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write((uuid.uuid4().hex + "\n").encode("ascii"))
        try:
            os.link(temporary, path)
        except FileExistsError:
            pass
        finally:
            temporary.unlink(missing_ok=True)
    value = path.read_text(encoding="ascii").strip()
    if not re.fullmatch("[0-9a-f]{32}", value):
        raise ValueError("doc-db のローカルプロジェクト ID の形式が不正です")
    return value


def project_identity(project_root: str | Path, runner=run_git) -> tuple[str, str]:
    root = Path(project_root).resolve()
    common = _common_git_dir(root, runner)
    if common is not None:
        code, remote = runner(["remote", "get-url", "origin"], root)
        if code == 0 and remote.strip():
            return _remote_identity(remote.strip(), root)
        code, names = runner(["remote"], root)
        if code != 0:
            raise ValueError("Git リモートの一覧を取得できません")
        others = names.splitlines()
        if len(others) == 1:
            code, remote = runner(["remote", "get-url", others[0]], root)
            if code != 0 or not remote.strip():
                raise ValueError("Git リモート URL を取得できません")
            return _remote_identity(remote.strip(), root)
        if others:
            raise ValueError("Git リモートが複数あります。対象を origin として設定してください")
    return "local", _local_identity(root, common)


def key_prefix(project_root: str | Path, runner=run_git) -> str:
    name, digest = project_identity(project_root, runner)
    return f"{KEY_PREFIX}.{name}.{digest}."


def key_for(project_root: str | Path, toc_key: str, runner=run_git) -> str:
    """[doc-db]の KEY。符号化できない[ToC 識別キー]（空・長すぎる）は `state_store.StateStoreError`。"""
    return key_prefix(project_root, runner) + state_store.encode_name(toc_key)


def generic_key_for(project_root: str | Path, runner=run_git) -> str:
    name, digest = project_identity(project_root, runner)
    return f"doc-link-generic.{name}.{digest}"


def series_for(project_root: str | Path, runner=run_git) -> str:
    root = Path(project_root).resolve()
    if _common_git_dir(root, runner) is None:
        return "main"
    code, branch = runner(["symbolic-ref", "--quiet", "--short", "HEAD"], root)
    if code != 0 or not branch.strip():
        raise ValueError("detached HEAD では doc-db を同期・検索できません")
    return branch.strip()
