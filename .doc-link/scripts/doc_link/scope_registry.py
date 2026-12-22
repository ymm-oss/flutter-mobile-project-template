"""[文書スコープ]の記録と、[読む範囲]の確定を行う共通モジュール（標準ライブラリのみ）。

要件 REQ-002 §6.1.9、設計 DES-005 §2.3 を実装する。入口 script ではないので、PEP 723 とロックは持たない
（使う script が宣言する）。保存と読取りは `state_store`、指定の展開は `target_spec` を使う。これらを再実装しない。

## 書く範囲と読む範囲

- 書く範囲は、今回の[Index 対象リスト]だけである。このモジュールは書き込む範囲を広げない
- 読む範囲は、今回の[Index 対象リスト]と、記録された[文書スコープ]を展開した文書の和集合である。読む範囲の文書は、
  ID の衝突の照合・リンクの検査での参照先の探索・付与で壊れるリンクの警告に、読むためだけに使う
- 読む範囲は、読むたびに、記録された指定から展開する。展開した一覧は保存しない（文書の追加・削除に追随するため）

## 記録

`record` は、成功した操作（`embed-dlid` の書き込みの実行・`index-dlid` の構築）が、`--key` と
確定した対象指定を記録する。内容が同じなら書き換えない。記録に失敗しても、操作の結果は変えず、警告の文を返す。
[文書スコープ]はキーごとの対象範囲の唯一の定義である。同じキーの既存の記録と違う
指定で置き換えるときは、変更前後（`ScopeRecord.changed`）と警告を返す。呼び出す入口は、それぞれの結果の
`scope_changed` と `warnings` に載せ、SKILL.md が、利用者へ伝える手順を持つ。

## `--key` だけの実行

読み取りだけの検査は、`--key` だけを渡したとき、そのキーの記録を[Index 対象指定]として使う（`parse_namespace`。
要件 REQ-002 §6.1.9）。呼び出し元が対象指定を書き写さなくてよい。記録があるキーに、記録と違う対象指定を併せて渡す
と拒否する（[文書スコープ]が唯一の定義であるため）。記録が無いキーでは、渡した指定を使う（記録しない）。

書き込む操作（`embed-dlid`・`index-dlid`）は、`parse_writer_namespace` を使う。`--key` だけを渡した
ときは、記録を使う。対象指定を併せて渡したときは、渡した指定を使い、成功すると記録を置き換える。

## 失敗

`resolve` は、次のときに `ScopeRegistryError` で失敗する。「無い」を空の範囲として扱わない。

- 記録が読めない・壊れている・保存した指定を受理できない（`kind` が `state_store` の失敗の種別を保つ）
- `require_scope` が真で、使える記録が 1 つも無い（記録の方法を案内する）
- `key` を指定して、そのキーの記録が無い
- 設定ファイルの `symlinks` を受理できない

展開で見つからなかったパス（削除・移動した文書）や、対象が 0 件になる記録は、失敗にしない。読めなかった
ディレクトリは、配下の文書を照合から外したことを警告に載せる。
"""

import os
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from . import state_store
from . import target_spec

RECORD_GUIDANCE = (
    "`embed-dlid` または `index-dlid` を `--key` と対象指定で実行して範囲を記録するか、"
    "`--key` と `--paths`・`--dirs` で対象を指定する"
)


class ScopeRegistryError(Exception):
    """[文書スコープ]の記録・読取り・展開の失敗。`errors` に自然文の理由を持つ。"""

    def __init__(self, errors: list[str], kind: str | None = None):
        super().__init__("; ".join(errors))
        self.errors = errors
        self.kind = kind


@dataclass
class ReadScope:
    """確定した[読む範囲]。

    - `files`: 読む範囲の文書（プロジェクトルート相対）。対象の文書を先に、残りを昇順に並べ、同じ実体は 1 つだけ残す
    - `outside`: `files` のうち、対象の文書の外の文書（記録された[文書スコープ]だけが示す文書）
    - `warnings`: 読めなかったディレクトリなど、読む範囲が完全でないことの自然文
    """

    files: list[str] = field(default_factory=list)
    outside: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ScopeRecord:
    """`record` の結果。

    - `warnings`: 呼び出し元の結果の `warnings` へ足す自然文。記録の失敗と、記録の変更を含む
    - `changed`: 同じキーの既存の記録を、違う指定で置き換えたときの `{"before": …, "after": …}`。初回の記録と、
      同じ内容の記録は `None`。呼び出し元の結果の `scope_changed` へ載せる
    """

    warnings: list[str] = field(default_factory=list)
    changed: dict | None = None


def record(root: str | Path, skill: str, spec: target_spec.TargetSpec) -> ScopeRecord:
    """`spec`（`--key` を持つ、確定した対象指定）を[文書スコープ]として記録する。

    記録に失敗しても、呼び出し元の操作は失敗にしない。操作の本体はすでに完了しているためである。
    同じキーの既存の記録と違う指定で置き換えたときは、変更前と後を返して警告する（要件 REQ-002 §6.1.9）。
    """
    if spec.key is None:
        return ScopeRecord()
    scope = {
        "key": spec.key,
        "paths": list(spec.paths),
        "dirs": list(spec.dirs),
        "exclude": list(spec.exclude),
    }
    outcome = ScopeRecord()
    before = None
    try:
        before = state_store.load_document_scope(Path(root), spec.key)
    except state_store.StateStoreError as exc:
        if exc.kind != state_store.KIND_MISSING:
            outcome.warnings.append(
                f"文書スコープ {spec.key!r} の既存の記録を読めなかったので、変更の有無を確かめられない"
                f"（新しい指定で置き換える）: {exc}"
            )
    try:
        written = state_store.save_document_scope(Path(root), skill, scope)
    except state_store.StateStoreError as exc:
        outcome.warnings.append(
            f"文書スコープを記録できなかった（操作は完了している）: {exc}"
        )
        return outcome
    if written and before is not None:
        after = state_store.load_document_scope(Path(root), spec.key)
        outcome.changed = {"before": before, "after": after}
        outcome.warnings.append(
            f"文書スコープ {spec.key!r} を、既存の記録と違う指定で置き換えた（変更前: {_brief(before)}、"
            f"変更後: {_brief(after)}）。このキーの DLID 索引は再構築が必要な場合がある"
        )
    return outcome


def _brief(scope: dict) -> str:
    return f"paths={scope['paths']}, dirs={scope['dirs']}, exclude={scope['exclude']}"


def resolve(
    root: str | Path,
    target_files: Iterable[str] = (),
    key: str | None = None,
    require_scope: bool = False,
) -> ReadScope:
    """[読む範囲]を確定する。

    - `target_files`: 今回の[Index 対象リスト]（`target_spec.expand` の `files`）。無ければ空
    - `key`: 指定したときは、そのキーの[文書スコープ]だけを使う。`None` なら、記録されたすべてを使う
    - `require_scope`: 真のとき、使える[文書スコープ]が 1 つも無ければ失敗にする
    """
    root = os.path.abspath(root)
    try:
        follow = target_spec.load_follow_symlinks(root)
    except target_spec.TargetSpecError as exc:
        raise ScopeRegistryError(list(exc.errors)) from exc

    try:
        keys = [key] if key is not None else state_store.list_scope_keys(Path(root))
        scopes = [state_store.load_document_scope(Path(root), each) for each in keys]
    except state_store.StateStoreError as exc:
        if exc.kind == state_store.KIND_MISSING and key is not None:
            raise ScopeRegistryError(
                [
                    f"文書スコープ {key!r} が記録されていない。{RECORD_GUIDANCE}"
                ],
                exc.kind,
            ) from exc
        raise ScopeRegistryError([str(exc)], exc.kind) from exc
    if require_scope and not scopes:
        raise ScopeRegistryError(
            [f"文書スコープが 1 つも記録されていない。{RECORD_GUIDANCE}"]
        )

    target = sorted(set(target_files))
    others: set[str] = set()
    warnings: list[str] = []
    for scope in scopes:
        expansion = target_spec.expand(_to_spec(root, scope, follow), root)
        others.update(expansion.files)
        warnings.extend(
            f"{problem.path}: ディレクトリを読めないので、配下の文書を照合から外した"
            for problem in expansion.problems
            if problem.reason == target_spec.PROBLEM_UNREADABLE
        )
    files = target_spec.dedupe_by_entity(root, [*target, *sorted(others - set(target))])
    target_set = set(target)
    return ReadScope(
        files=files,
        outside=[path for path in files if path not in target_set],
        warnings=sorted(set(warnings)),
    )


def _to_spec(root: str, scope: dict, follow: bool) -> target_spec.TargetSpec:
    """記録された指定を、引数で渡した指定と同じ規則で検証し直して、展開できる指定にする。"""
    try:
        return target_spec.TargetSpec(
            key=scope["key"],
            paths=tuple(
                target_spec.normalize_path(root, item) for item in scope["paths"]
            ),
            dirs=tuple(
                target_spec.normalize_pattern(root, item) for item in scope["dirs"]
            ),
            exclude=tuple(
                target_spec.normalize_pattern(root, item) for item in scope["exclude"]
            ),
            follow_symlinks=follow,
        )
    except target_spec.TargetSpecError as exc:
        raise ScopeRegistryError(
            [
                f"文書スコープ {scope['key']!r} の指定を受理できない: {'; '.join(exc.errors)}"
            ],
            state_store.KIND_CORRUPT,
        ) from exc


def is_key_only(namespace) -> bool:
    """`--key` だけが渡されたか（実キーで、対象の指定を併せて渡していない）。

    この形のとき、対象指定は記録された[文書スコープ]から来る。呼び出し側は、結果に指定の出所を示すために使う。
    """
    key = getattr(namespace, "key", None)
    return key not in (
        None,
        "",
        target_spec.RESERVED_KEY,
    ) and not target_spec.has_target_arguments(namespace)


def is_keyless(namespace) -> bool:
    """`--key` も対象の指定も渡されていないか。"""
    return getattr(
        namespace, "key", None
    ) is None and not target_spec.has_target_arguments(namespace)


def all_recorded_spec(root: str | Path) -> target_spec.TargetSpec:
    """記録されたすべての[文書スコープ]の合算を、1 つの対象指定にして返す。

    読み取りだけの検査が `--key` を省略したときに使う。記録が 1 つも無い、または読めない・壊れているときは、
    空の範囲として扱わず、`TargetSpecError` で失敗する。
    """
    root = os.path.abspath(root)
    follow = target_spec.load_follow_symlinks(root)
    try:
        keys = state_store.list_scope_keys(Path(root))
        scopes = [state_store.load_document_scope(Path(root), key) for key in keys]
    except state_store.StateStoreError as exc:
        raise target_spec.TargetSpecError([str(exc)]) from exc
    if not scopes:
        raise target_spec.TargetSpecError(
            [f"文書スコープが 1 つも記録されていない。{RECORD_GUIDANCE}"]
        )
    try:
        specs = tuple(_to_spec(root, scope, follow) for scope in scopes)
    except ScopeRegistryError as exc:
        raise target_spec.TargetSpecError(list(exc.errors)) from exc
    return target_spec.TargetSpec(scopes=specs, follow_symlinks=follow)


def parse_namespace(
    namespace, root: str | Path, allow_all_scopes: bool = False
) -> target_spec.TargetSpec:
    """読み取りだけの検査の[Index 対象指定]を作る。

    - `allow_all_scopes` が真で、`--key` も対象の指定も渡されていないときは、記録されたすべての[文書スコープ]の
      合算を使う（`all_recorded_spec`）。
    - `--key` だけを渡したときは、そのキーの記録された[文書スコープ]を使う
    - 記録があるキーに対象の指定を併せて渡したときは、記録と同じなら通し、違うなら拒否する。[文書スコープ]が
      キーごとの対象範囲の唯一の定義なので、検査が別の範囲を使えないようにする（要件 REQ-002 §6.1.9）
    - 記録が無いキーに対象の指定を併せて渡したとき（記録を作る前の最初の検査など）は、渡した指定を使う。記録しない
    - `--key` なしの対象指定や `--key all` は、`target_spec.parse_namespace` が拒否する

    記録が無く対象の指定も無いとき、記録を受理できないときは、何も読まずに `TargetSpecError` で失敗する。
    """
    if allow_all_scopes and is_keyless(namespace):
        return all_recorded_spec(root)
    if is_key_only(namespace):
        return recorded_spec(root, namespace.key)
    given = target_spec.parse_namespace(namespace, root)
    if given.key in (None, "", target_spec.RESERVED_KEY):
        return given
    recorded = _recorded_spec_or_none(root, given.key)
    if recorded is None or _same_target(recorded, given):
        return given
    raise target_spec.TargetSpecError(
        [
            f"文書スコープ {given.key!r} の記録は渡された対象の指定と違う"
            f"（記録: {_brief_spec(recorded)}、渡した指定: {_brief_spec(given)}）。"
            "検査の範囲を決めるのは記録された文書スコープだけである。対象の指定を渡さずに `--key` だけで実行する。"
            "範囲を変えるときは、`embed-dlid` または `index-dlid` を新しい指定で実行して記録する"
        ]
    )


def parse_writer_namespace(namespace, root: str | Path) -> target_spec.TargetSpec:
    """書き込む操作（`embed-dlid`・`index-dlid`）の[Index 対象指定]を作る。

    - `--key` だけを渡したときは、そのキーの記録された[文書スコープ]を使う（`recorded_spec`）。範囲は、利用者が
      過去に明示して記録したものだけであり、暗黙の全件ではない。記録が無いときは、何も読み書きせずに失敗して
      記録の方法を案内する
    - 対象の指定を併せて渡したときは、渡した指定を使う。書き込む操作が成功すると、その指定が[文書スコープ]を
      置き換える（`record`）。範囲を変える手段は、これだけである
    - 引数なし、`--key all`、`--key` なしの対象指定は、
      `target_spec.parse_namespace` が拒否する
    """
    if is_key_only(namespace):
        return recorded_spec(root, namespace.key)
    return target_spec.parse_namespace(namespace, root)


def _same_target(left: target_spec.TargetSpec, right: target_spec.TargetSpec) -> bool:
    """正規化した `paths`・`dirs`・`exclude` が、順序を問わず一致するか。"""
    return (
        set(left.paths) == set(right.paths)
        and set(left.dirs) == set(right.dirs)
        and set(left.exclude) == set(right.exclude)
    )


def _brief_spec(spec: target_spec.TargetSpec) -> str:
    return f"paths={list(spec.paths)}, dirs={list(spec.dirs)}, exclude={list(spec.exclude)}"


def recorded_spec(root: str | Path, key: str) -> target_spec.TargetSpec:
    """`key` の記録された[文書スコープ]を、引数で渡した指定と同じ規則で検証し直して返す。"""
    spec = _recorded_spec_or_none(root, key)
    if spec is None:
        raise target_spec.TargetSpecError(
            [
                f"文書スコープ {key!r} が記録されていない。{RECORD_GUIDANCE}"
            ]
        )
    return spec


def _recorded_spec_or_none(root: str | Path, key: str) -> target_spec.TargetSpec | None:
    """`key` の記録を指定にして返す。記録が無いときは `None`。読めない・壊れているときは失敗にする。"""
    root = os.path.abspath(root)
    follow = target_spec.load_follow_symlinks(root)
    try:
        scope = state_store.load_document_scope(Path(root), key)
    except state_store.StateStoreError as exc:
        if exc.kind == state_store.KIND_MISSING:
            return None
        raise target_spec.TargetSpecError([str(exc)]) from exc
    try:
        return _to_spec(root, scope, follow)
    except ScopeRegistryError as exc:
        raise target_spec.TargetSpecError(list(exc.errors)) from exc
