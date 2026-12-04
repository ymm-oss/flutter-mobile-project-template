"""検索のタスクの語を、文書の本文と照合する共通モジュール（DES-006 §2「本文の語の照合」、REQ-004 FR-006）。

[検索 AI]に見せる[文書情報]（タイトル・目的・内容概要・適用作業・キーワード・見出し）は、本文の語を網羅しない。
本文にしか無い語（要件の番号、関数名、設定のキーなど）でタスクが書かれたとき、[検索 AI]には手がかりが無い。
このモジュールは、タスクから語を取り出し、各文書の本文にその語があるかを、決定論的に調べる。調べた結果は
[検索 AI]の判断の材料であり、文書を候補から外す根拠にはしない（語が無い文書も、[検索 AI]が判定する）。

入口 script ではないので、PEP 723 とロックは持たない。標準ライブラリと `markdown_reader` だけを使う。

## 語

タスクを NFKC で正規化し、次の 4 種類を語とする。字種の切れ目が、辞書なしに決められる語の境目だからである。

- 英数字の語: ASCII の英数字が `-`・`_`・`.` でつながった 1 かたまり（例: `FR-021`、`docdb_failed`、`config.json`）。
  英字を 1 つも含まないかたまり（`3`、`0.5` など）と、1 文字のかたまりは、語としない
- カタカナの語: カタカナ（長音符を含む）が `MIN_KATAKANA_CHARS` 文字以上続くかたまり（例: `サンドボックス`）
- 漢字の語: 漢字（`々` を含む）が `MIN_KANJI_CHARS` 文字以上続くかたまり（例: `参照情報`、`実機`）。漢字の語は、
  ありふれたものが多い（多くの文書の本文にある）。ありふれた語の扱いは、下の「ありふれた語」に定める
- 引用された語句: `「」`・`『』`・`""`・`“”`・バッククォートで囲まれた、改行を含まない語句（例: `「強制スイッチ」`）。
  囲みの中の文字列を、そのまま 1 つの語とする。囲まれた語句は、「その語句そのものを探している」という、タスクを書いた側の
  指定でもある（`extract_quoted_terms` が、囲まれていた語句を返す。[検索 AI]は、囲まれた語句が本文に無い文書を、
  意味が近くても `yes` にしない）
- ひらがなでつながった語句: 漢字・カタカナ・英数字のかたまりが、短いひらがなでつながったもの（例: `書き写しの誤`、
  `参照情報の定義`）。ひらがなを含む語句は、辞書なしには 1 つに決めて切り出せないので、`extract_phrases` が
  候補を挙げ、呼び出し側（`search_prepare`）が、どれかの文書の本文にそのまま現れた候補だけを、語として使う。
  囲まれた語句と違い、「その語句そのものの指定」にはならない

それ以外の日本語の語（ひらがなの語、1 文字の漢字、本文にそのまま現れないひらがなを含む語句）は取り出さない（日本語の意味の関連は、[検索 AI]が[文書情報]から判断する）。大文字と小文字は
区別しない。同じ語は 1 回だけ取り出し、タスクでの最初の書き方を保つ。並びは、タスクでの出現の順である。

## 照合

本文（frontmatter を除く）の各行を、NFKC で正規化して小文字にし、空白を詰めて、語と照合する。語の端が ASCII の
英数字のときは、その隣が ASCII の英数字でない位置だけを一致とする（`db` は `docdb_failed` の中では一致しない。
`index_docs` は `index_docs.py` に一致する）。語の端がカタカナのときは、その隣がカタカナでない位置だけを一致とする
（`ボックス` は `サンドボックス` の中では一致しない）。語の端が漢字のときは、隣の文字を問わない（`参照` は
`参照情報` の中でも一致する。漢字の語は、より長い複合語の一部として書かれることが多いためである）。行は、その行を含む最も内側の見出しのセクションに属する。
見出しの読取りは `markdown_reader`（DES-008）による。

## ありふれた語

語がある文書の数が、照合できた文書の数の `COMMON_TERM_RATIO` を超える語は、ほとんどの文書にあり、文書を見分ける
手がかりにならない。`is_common` が、この判定を行う。呼び出し側（`search_prepare`）は、ありふれた語について、
一致の数だけを見せ、行と見出しを省く（[検索 AI]に見せる量と、手がかりにならない情報を減らすため）。

## 仕様の解釈（設計書が値を定めていない点）

- 語ごとに見せる行の数の上限 `MAX_LINES_PER_TERM` と、1 行の文字数の上限 `MAX_LINE_CHARS` は、暫定の値である
  （設計書では TBD。実測で決める）。上限を超えた行は見せないが、一致の数（`count`）には数える
- ありふれた語とする割合 `COMMON_TERM_RATIO` と、漢字の語とする最小の文字数 `MIN_KANJI_CHARS` も、暫定の値である
- カタカナの語とする最小の文字数 `MIN_KATAKANA_CHARS` と、引用された語句の文字数の範囲（`MIN_QUOTED_CHARS` 以上
  `MAX_QUOTED_CHARS` 以下）も、暫定の値である
- ひらがなでつながった語句の、間のひらがなの文字数の上限 `MAX_CONNECTING_HIRAGANA`、候補とする最小の文字数
  `MIN_PHRASE_CHARS`、1 つの候補に含めるかたまりの数の上限 `MAX_PHRASE_PARTS` も、暫定の値である
"""

import re
import unicodedata

from . import markdown_reader

MAX_LINES_PER_TERM = 3
MAX_LINE_CHARS = 200

MIN_KATAKANA_CHARS = 3
MIN_KANJI_CHARS = 2
COMMON_TERM_RATIO = 0.5
MIN_QUOTED_CHARS = 2
MAX_QUOTED_CHARS = 100
MAX_CONNECTING_HIRAGANA = 3
MIN_PHRASE_CHARS = 5
MAX_PHRASE_PARTS = 6

_ASCII_CLASS = "a-z0-9"
_KATAKANA_CLASS = "ァ-ヶー"
_ASCII_TERM_PATTERN = re.compile(r"[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*")
_LETTER_PATTERN = re.compile(r"[A-Za-z]")
_KATAKANA_TERM_PATTERN = re.compile(f"[{_KATAKANA_CLASS}]{{{MIN_KATAKANA_CHARS},}}")
_KATAKANA_LETTER_PATTERN = re.compile(r"[ァ-ヶ]")
_KANJI_TERM_PATTERN = re.compile(f"[一-龥々]{{{MIN_KANJI_CHARS},}}")
_QUOTED_BODY = f"{{{MIN_QUOTED_CHARS},{MAX_QUOTED_CHARS}}}"
_QUOTED_PATTERN = re.compile(
    "|".join(
        f"{re.escape(opening)}([^{re.escape(closing)}\\n]{_QUOTED_BODY}){re.escape(closing)}"
        for opening, closing in (
            ("「", "」"),
            ("『", "』"),
            ('"', '"'),
            ("“", "”"),
            ("`", "`"),
        )
    )
)
_PART = r"(?:[一-龥々]+|[ァ-ヶー]+|[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*)"
_CONNECTOR = f"[ぁ-ゖ]{{1,{MAX_CONNECTING_HIRAGANA}}}"
_PART_PATTERN = re.compile(_PART)
_CHAIN_PATTERN = re.compile(f"{_PART}(?:{_CONNECTOR}{_PART})+")


def _fold(text: str) -> str:
    """照合に使う形にする。全角半角（NFKC）と大文字小文字を揃え、空白を詰める。"""
    return " ".join(unicodedata.normalize("NFKC", text).lower().split())


def extract_terms(task: str) -> list[str]:
    """タスクから語を取り出す。並びはタスクでの出現の順で、同じ語（大文字小文字を区別しない）は 1 回だけ。"""
    text = unicodedata.normalize("NFKC", task)
    found: list[tuple[int, int, str]] = []
    for match in _QUOTED_PATTERN.finditer(text):
        phrase = " ".join(next(group for group in match.groups() if group).split())
        if len(phrase) >= MIN_QUOTED_CHARS:
            found.append((match.start(), 0, phrase))
    for match in _ASCII_TERM_PATTERN.finditer(text):
        term = match.group(0)
        if len(term) >= 2 and _LETTER_PATTERN.search(term):
            found.append((match.start(), 1, term))
    for match in _KATAKANA_TERM_PATTERN.finditer(text):
        if _KATAKANA_LETTER_PATTERN.search(match.group(0)):
            found.append((match.start(), 1, match.group(0)))
    for match in _KANJI_TERM_PATTERN.finditer(text):
        found.append((match.start(), 1, match.group(0)))
    terms: list[str] = []
    seen: set[str] = set()
    for _start, _order, term in sorted(found):
        key = _fold(term)
        if key not in seen:
            seen.add(key)
            terms.append(term)
    return terms


def extract_quoted_terms(task: str) -> list[str]:
    """`extract_terms` が返す語のうち、タスクの中で引用符に囲まれていた語句だけを返す（書き方と並びは同じ）。

    囲まれた語句は、タスクを書いた側が「その語句そのものを探している」と示したものである。
    """
    text = unicodedata.normalize("NFKC", task)
    quoted = {
        _fold(next(group for group in match.groups() if group))
        for match in _QUOTED_PATTERN.finditer(text)
    }
    return [term for term in extract_terms(task) if _fold(term) in quoted]


def extract_phrases(task: str) -> list[str]:
    """タスクから、ひらがなでつながった語句の候補を取り出す（例: `書き写しの誤`、`参照情報の定義`）。

    漢字・カタカナ・英数字のかたまりが、`MAX_CONNECTING_HIRAGANA` 文字以下のひらがなでつながった並びを見つけ、
    その中の連続する 2 つ以上のかたまり（`MAX_PHRASE_PARTS` 個まで）を、間のひらがなごと 1 つの候補とする。
    候補は、かたまりで始まり、かたまりで終わる（後ろのひらがなは、送り仮名か助詞かを辞書なしに決められないので含めない）。
    `MIN_PHRASE_CHARS` 文字に満たない候補と、引用符で囲まれた部分は、対象にしない。

    候補は、本文にそのまま現れたものだけを、語として使う（選ぶのは呼び出し側）。並びは、タスクでの出現の順で、
    同じ位置から始まる候補は長いものが先である。
    """
    text = unicodedata.normalize("NFKC", task)
    text = _QUOTED_PATTERN.sub("\n", text)
    phrases: list[str] = []
    seen: set[str] = set()
    for chain in _CHAIN_PATTERN.finditer(text):
        parts = [
            (chain.start() + part.start(), chain.start() + part.end())
            for part in _PART_PATTERN.finditer(chain.group(0))
        ]
        for first in range(len(parts)):
            last_limit = min(len(parts), first + MAX_PHRASE_PARTS)
            for last in range(last_limit - 1, first, -1):
                phrase = text[parts[first][0] : parts[last][1]]
                key = _fold(phrase)
                if len(phrase) >= MIN_PHRASE_CHARS and key not in seen:
                    seen.add(key)
                    phrases.append(phrase)
    return phrases


def is_common(documents_with_term: int, documents_checked: int) -> bool:
    """語が、照合できた文書の `COMMON_TERM_RATIO` を超える数の文書にあるか（ありふれた語か）。"""
    return documents_with_term > documents_checked * COMMON_TERM_RATIO


def _edge_class(char: str) -> str | None:
    """語の端の文字の字種。隣に同じ字種の文字が続く位置は、語の途中なので、一致としない。"""
    if re.fullmatch(f"[{_ASCII_CLASS}]", char):
        return _ASCII_CLASS
    if re.fullmatch(f"[{_KATAKANA_CLASS}]", char):
        return _KATAKANA_CLASS
    return None


def _matcher(term: str) -> re.Pattern:
    folded = _fold(term)
    left, right = _edge_class(folded[0]), _edge_class(folded[-1])
    return re.compile(
        (f"(?<![{left}])" if left else "")
        + re.escape(folded)
        + (f"(?![{right}])" if right else "")
    )


def _shorten(line: str) -> str:
    """見せる行にする。[DLID]を取り除き（検索 AI に ID を見せない）、空白を詰め、長い行は切る。"""
    text = " ".join(markdown_reader.DLID_PATTERN.sub("", line).split())
    if len(text) > MAX_LINE_CHARS:
        return text[:MAX_LINE_CHARS] + "…"
    return text


def match_document(text: str, terms: list[str]) -> dict[str, dict]:
    """文書の本文で、語ごとの一致を調べる。

    返すのは、一致のあった語だけを持つ表（語 → `count`・`section_ids`・`lines`）である。`section_ids` は、
    一致した行が属するセクションの[セクション ID]（出現の順。重ねない。[セクション ID]の無い見出しと、
    最初の見出しより前の行は入らない）。`lines` は、一致した行（[DLID]を取り除き、空白を詰め、長い行は切る）の
    先頭の `MAX_LINES_PER_TERM` 行。
    """
    if not terms:
        return {}
    document = markdown_reader.read_document(text)
    start = document.frontmatter.body_start_line if document.frontmatter.present else 0
    headings = sorted(document.headings, key=lambda heading: heading.start_line)
    matchers = {term: _matcher(term) for term in terms}
    found: dict[str, dict] = {}
    position = -1
    for index in range(start, len(document.lines)):
        while (
            position + 1 < len(headings) and headings[position + 1].start_line <= index
        ):
            position += 1
        line = document.lines[index]
        folded = _fold(line)
        for term, matcher in matchers.items():
            count = sum(1 for _ in matcher.finditer(folded))
            if count == 0:
                continue
            entry = found.setdefault(term, {"count": 0, "section_ids": [], "lines": []})
            entry["count"] += count
            section_id = headings[position].section_id if position >= 0 else None
            if section_id is not None and section_id not in entry["section_ids"]:
                entry["section_ids"].append(section_id)
            if len(entry["lines"]) < MAX_LINES_PER_TERM:
                entry["lines"].append(_shorten(line))
    return found
