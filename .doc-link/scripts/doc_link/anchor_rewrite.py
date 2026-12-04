"""DLID 付与で変わる見出しアンカーへの Markdown 参照を更新する。"""

import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote, unquote

from .markdown_reader import MarkdownDocument, has_scheme, read_document, split_destination

_FRAGMENT = re.compile(r"""#[^\s<>()\[\]"'`]+""")


def _links(document: MarkdownDocument) -> Counter:
    return Counter(
        [("link", link.href, link.title) for link in document.links]
        + [("definition", ref.href, ref.title) for ref in document.references]
    )


def rewrite(
    source: Path, text: str, changes: dict[Path, dict[str, str]],
) -> tuple[str, int]:
    """相対 Markdown リンクだけを更新する。判断できない書式はエラーにする。"""
    document = read_document(text)
    original = _links(document)
    replacements = {}
    for kind, href, title in original:
        path, fragment = split_destination(href)
        if fragment is None or has_scheme(href) or path.startswith("/"):
            continue
        target = (source.parent / path).resolve() if path else source
        new = changes.get(target, {}).get(fragment)
        if new is not None:
            replacements[(kind, href, title)] = (
                kind, href.partition("#")[0] + "#" + quote(new), title,
            )
    if not replacements:
        return text, 0

    def projected(links):
        result = Counter()
        for key, count in links.items():
            result[replacements.get(key, key)] += count
        return result

    expected = projected(original)
    current = original
    fragments = {split_destination(key[1])[1] for key in replacements}
    for matched in reversed(list(_FRAGMENT.finditer(text))):
        fragment = unquote(matched.group()[1:])
        if fragment not in fragments:
            continue
        for new in sorted({mapping[fragment] for mapping in changes.values() if fragment in mapping}):
            raw = matched.group()[1:]
            replacement = quote(new) if "%" in raw else new
            trial = text[:matched.start()] + "#" + replacement + text[matched.end():]
            updated = _links(read_document(trial))
            removed = current - updated
            if removed and all(key in replacements for key in removed) and (
                projected(removed) == updated - current
            ):
                text, current = trial, updated
                break
    if current != expected or read_document(text).headings != document.headings:
        hrefs = ", ".join(sorted({key[1] for key in current if key in replacements}))
        raise ValueError(f"見出しリンクを安全に更新できない: {hrefs}")
    return text, sum(original[key] for key in replacements)
