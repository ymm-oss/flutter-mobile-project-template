"""検索基盤と DLID 発行形式の共有設定（`.doc-link/config.json`）を扱う。

DES-011 §2.1・§2.4、REQ-006 FR-020・FR-029・AC-048・AC-050（D-065）を実装する。入口 script ではないので、
PEP 723 とロックは持たない。設定ファイルの書式を知るのは、このモジュールだけである。

- 基盤判定、DLID 付与、設定の入口で読み取る
- 書く（`save`）のは、設定の入口（`config-backend`）だけである。構築・検索は、設定を書かない

## 設定ファイル

プロジェクトルート直下の `.doc-link/config.json`。`backend` は `"auto"`（[doc-db]を先に試す）
または `"toc"`（[doc-db]へ接続も起動もせず、[ToC]を使う）。
`dlid_format` は新規発行にだけ効き、`"short"`（既定）または `"long"` を指定できる。

- ファイルが無い、またはキー `backend` が無いときは、`auto` である
- 読めない（権限・ディレクトリである）、UTF-8 でない、JSON として解釈できない、オブジェクトでない、
  未知のキーがある、設定値が定義外のときは、`BackendConfigError` である。既定へ黙って戻さない
  （誤記のまま[doc-db]へ接続しないため）。原因（ファイルと箇所）を自然文の配列で持つ
- 管理状態（`.doc-link/documents/`・`.doc-link/tocs/`）の走査は、この直下のファイルを読まない

## 書き込み

`save` は、指定された項目だけを変更する。書く前に必ず `load` で現在の設定を読むので、
受理できない設定ファイルは上書きせず、`BackendConfigError` を返す。値が現在の値と同じとき（ファイルが無い、
またはキーが無くて `auto` のときを含む）は、書き換えない。書き込みは、管理状態と同じ原子的な置き換え
（`state_store.write_if_changed`）で、一時ファイルは `.doc-link/local/work/config-backend/` に置く。
"""

import json
from dataclasses import dataclass
from pathlib import Path

from . import state_store
from .markdown_reader import DEFAULT_DLID_FORMAT, DLID_FORMATS

CONFIG_NAME = "config.json"
KEY_BACKEND = "backend"
KEY_DLID_FORMAT = "dlid_format"

#: 書き込みの一時ファイルの置き場（`.doc-link/local/work/<skill>/`）を決める SKILL の名前
WRITE_SKILL = "config-backend"

BACKEND_AUTO = "auto"
BACKEND_TOC = "toc"
BACKENDS = (BACKEND_AUTO, BACKEND_TOC)

ALLOWED_KEYS = frozenset({KEY_BACKEND, KEY_DLID_FORMAT})


class BackendConfigError(Exception):
    """設定ファイルを受理できない。`errors` は自然文の配列。"""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


@dataclass(frozen=True)
class BackendConfig:
    """読んだ設定。`backend` は `auto` か `toc`。`present` は、設定ファイルがあったか。"""

    backend: str
    present: bool
    configured_dlid_format: str | None = None
    has_backend_key: bool = False

    @property
    def dlid_format(self) -> str:
        return self.configured_dlid_format or DEFAULT_DLID_FORMAT


@dataclass(frozen=True)
class SaveResult:
    """書き込みの結果。`previous` は変更の前の値、`backend` は指定された値。

    `changed` は、設定ファイルを書いたか。`present_before` は、書く前に設定ファイルがあったか。
    """

    previous: str
    backend: str
    changed: bool
    present_before: bool
    previous_dlid_format: str
    dlid_format: str


def config_path(project_root: str | Path) -> Path:
    return Path(project_root) / state_store.STATE_DIR_NAME / CONFIG_NAME


def load(project_root: str | Path) -> BackendConfig:
    """設定を読む。欠けたキーは既定値を使い、不正な設定は拒否する。"""
    path = config_path(project_root)
    shown = f"{state_store.STATE_DIR_NAME}/{CONFIG_NAME}"
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return BackendConfig(BACKEND_AUTO, False)
    except OSError as exc:
        raise BackendConfigError([f"{shown} を読めない: {exc}"]) from exc
    try:
        data = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise BackendConfigError([f"{shown} が UTF-8 でない: {exc}"]) from exc
    except json.JSONDecodeError as exc:
        raise BackendConfigError(
            [
                f"{shown} が JSON として解釈できない（{exc.lineno} 行 {exc.colno} 列）: {exc.msg}"
            ]
        ) from exc
    if not isinstance(data, dict):
        raise BackendConfigError([f"{shown} は JSON のオブジェクトでなければならない"])
    unknown = sorted(set(data) - ALLOWED_KEYS)
    if unknown:
        raise BackendConfigError(
            [
                f"{shown} に定義に無いキーがある: {', '.join(unknown)}"
                f"（使えるキー: {', '.join(sorted(ALLOWED_KEYS))}）"
            ]
        )
    value = data.get(KEY_BACKEND, BACKEND_AUTO)
    if not isinstance(value, str) or value not in BACKENDS:
        raise BackendConfigError(
            [
                f'{shown} の {KEY_BACKEND} は "{BACKEND_AUTO}" か "{BACKEND_TOC}" でなければならない'
            ]
        )
    dlid_format = data.get(KEY_DLID_FORMAT)
    if KEY_DLID_FORMAT in data and (
        not isinstance(dlid_format, str) or dlid_format not in DLID_FORMATS
    ):
        raise BackendConfigError(
            [f'{shown} の {KEY_DLID_FORMAT} は "short" か "long" でなければならない']
        )
    return BackendConfig(value, True, dlid_format, KEY_BACKEND in data)


def save(
    project_root: str | Path, backend: str | None = None,
    dlid_format: str | None = None,
) -> SaveResult:
    """設定を書く。受理できない設定ファイルは上書きしない。値が現在の値と同じなら、書き換えない。

    `backend` が `auto` か `toc` でないときは `ValueError`（何も書かない）。設定ファイルを受理できない、
    または書き込みに失敗したときは `BackendConfigError`（旧い設定ファイルは残る）。
    """
    if backend is None and dlid_format is None:
        raise ValueError("backend または dlid_format を指定してください")
    if backend is not None and (not isinstance(backend, str) or backend not in BACKENDS):
        raise ValueError(
            f'backend は "{BACKEND_AUTO}" か "{BACKEND_TOC}" でなければならない: {backend!r}'
        )
    if dlid_format is not None and (
        not isinstance(dlid_format, str) or dlid_format not in DLID_FORMATS
    ):
        raise ValueError(f"定義されていない dlid_format: {dlid_format!r}")
    current = load(project_root)
    new_backend = current.backend if backend is None else backend
    new_format = current.dlid_format if dlid_format is None else dlid_format
    changed = new_backend != current.backend or new_format != current.dlid_format
    result = SaveResult(
        current.backend, new_backend, changed, current.present,
        current.dlid_format, new_format,
    )
    if not changed:
        return result
    values = {}
    if current.has_backend_key or new_backend != current.backend:
        values[KEY_BACKEND] = new_backend
    if current.configured_dlid_format is not None or new_format != current.dlid_format:
        values[KEY_DLID_FORMAT] = new_format
    data = (json.dumps(values, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    try:
        state_store.write_if_changed(
            Path(project_root), WRITE_SKILL, config_path(project_root), data
        )
    except state_store.StateStoreError as exc:
        shown = f"{state_store.STATE_DIR_NAME}/{CONFIG_NAME}"
        raise BackendConfigError([f"{shown} を書き込めない: {exc}"]) from exc
    return result
