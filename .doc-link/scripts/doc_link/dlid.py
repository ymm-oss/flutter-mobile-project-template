"""DLID の発行と、複数の文書にまたがる DLID の重複の検出を持つ共通モジュール。

DES-008 §1 と REQ-001 D-028・D-029 の、発行と重複検出の部分を実装する。入口 script ではないので、PEP 723 と
ロックは持たない。DLID の形式の認識は `markdown_reader.is_dlid` を使い、ここでは再実装しない。

このモジュールが持たないもの（別タスクの範囲）: 管理状態の全キーとの照合、原本の候補の判定・提示、再発行、
原本への書き込み。重複は報告するだけである。

仕様の解釈（設計書が値や形式を定めていない点）

- 候補は長形式なら60ビット、短形式なら30ビットの乱数から生成する。使用済み ID との照合は発行計画で行う。
- [DLID]として扱う箇所は、frontmatter の `doc_link_id` と、見出しの行の末尾の語（`Heading.section_id`）だけである。
  リンクの title の[DLID]は含めない
- [文書 ID]と[セクション ID]は同じ[DLID]の空間にあるものとして扱う（D-029 は「同じ[DLID]（文書の ID または
  セクションの ID）が複数の箇所にある」と定める）。文書の ID と見出しの ID が同じ値でも重複として報告する
- 同じ文書の中の複数の見出しが同じ[DLID]を持つ場合も重複として報告する。同じパスの文書が入力に複数回現れたとき
  は、別の文書として数える
- 文書の ID の位置の `line` は `None` にする（frontmatter の中の位置は読取りの結果が持たない）。見出しの `line` は
  見出しの開始行（0 始まり）である
"""

import secrets
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from .markdown_reader import (
    CROCKFORD_ALPHABET, DEFAULT_DLID_FORMAT, DLID_FORMATS, MarkdownDocument,
    is_dlid, read_document,
)

KIND_DOCUMENT = "document"
KIND_SECTION = "section"
MAX_ISSUE_ATTEMPTS = 100


class IssuanceExhausted(Exception):
    """衝突しない ID を発行できなかった。"""

    def __init__(self) -> None:
        super().__init__(f"DLID 候補が {MAX_ISSUE_ATTEMPTS} 回衝突したため発行できない")


class UniqueIssuer:
    """最初の発行時に対象文書と照合専用文書から既存 ID を集める。

    管理状態の ID は照合せず、同じ呼び出し内で採用した候補の再利用も防ぐ。
    """

    def __init__(
        self, root: Path, issue: Callable[[], str], *,
        documents: Iterable[tuple[str, MarkdownDocument]] = (),
        reserved_files: Iterable[str] = (),
    ) -> None:
        self._root = root
        self._issue = issue
        self._documents = tuple(documents)
        self._reserved_files = sorted(set(reserved_files).difference(
            path for path, _ in self._documents
        ))
        self._used: set[str] | None = None
        self._warnings: list[str] = []

    @property
    def warnings(self) -> tuple[str, ...]:
        return tuple(self._warnings)

    def _build_used(self) -> set[str]:
        used = set()

        def reserve(document: MarkdownDocument) -> None:
            if doc_id := document.frontmatter.doc_link_id:
                used.add(doc_id)
            used.update(h.section_id for h in document.headings if h.section_id)

        for _, document in self._documents:
            reserve(document)
        for path in self._reserved_files:
            try:
                reserve(read_document((self._root / path).read_bytes().decode("utf-8")))
            except UnicodeDecodeError as exc:
                self._warnings.append(f"{path}: UTF-8 として読めないので照合から外した: {exc}")
            except OSError as exc:
                self._warnings.append(f"{path}: 読めないので照合から外した: {exc}")
        return used

    def __call__(self) -> str:
        if self._used is None:
            self._used = self._build_used()
        for _ in range(MAX_ISSUE_ATTEMPTS):
            candidate = self._issue()
            if candidate not in self._used:
                self._used.add(candidate)
                return candidate
        raise IssuanceExhausted()


def issue_dlid(dlid_format: str = DEFAULT_DLID_FORMAT) -> str:
    """指定形式の DLID 候補を暗号論的乱数から生成する。"""
    if dlid_format not in DLID_FORMATS:
        raise ValueError(f"DLID の形式として定義されていない: {dlid_format}")
    prefix, length = DLID_FORMATS[dlid_format]
    number = secrets.randbits(length * 5)
    chars = []
    for _ in range(length):
        chars.append(CROCKFORD_ALPHABET[number & 0x1F])
        number >>= 5
    value = prefix + "".join(reversed(chars))
    if not is_dlid(value):
        raise RuntimeError(f"発行した値が DLID の形式を満たさない: {value}")
    return value


@dataclass(frozen=True)
class DlidLocation:
    """[DLID]のある箇所。`kind` は `document`（doc_link_id）か `section`（見出しの末尾の語）。"""

    path: str
    kind: str
    line: int | None
    heading_text: str | None


@dataclass(frozen=True)
class DuplicateDlid:
    dlid: str
    locations: tuple[DlidLocation, ...]


def find_duplicates(documents: Iterable[tuple[str, str]]) -> list[DuplicateDlid]:
    """（パス、本文）の組から、複数の箇所にある[DLID]を、該当するすべての箇所を添えて返す。

    返す順は、[DLID]の昇順。箇所は入力の順と見出しの出現順。
    """
    found: dict[str, list[DlidLocation]] = {}
    for path, text in documents:
        document = read_document(text)
        doc_id = document.frontmatter.doc_link_id
        if doc_id is not None:
            found.setdefault(doc_id, []).append(
                DlidLocation(
                    path=path, kind=KIND_DOCUMENT, line=None, heading_text=None
                )
            )
        for heading in document.headings:
            if heading.section_id is not None:
                found.setdefault(heading.section_id, []).append(
                    DlidLocation(
                        path=path,
                        kind=KIND_SECTION,
                        line=heading.start_line,
                        heading_text=heading.text,
                    )
                )
    return [
        DuplicateDlid(dlid=dlid, locations=tuple(locations))
        for dlid, locations in sorted(found.items())
        if len(locations) > 1
    ]
