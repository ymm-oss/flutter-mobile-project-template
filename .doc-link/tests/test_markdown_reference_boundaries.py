"""上流 doc-link b2dba78 の Markdown・参照・内容ハッシュの単体テストを移植する。"""

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".doc-link" / "scripts"))

from doc_link import content_hash, markdown_reader, reference_check, references


DOC_ID = "dl-0123ab"
SECTION_ID = "DLID-0123456789ab"
OTHER_ID = "dl-7k3m2x"
RECORD = "0123456789ab"
WHEN = "2026-11-13T00:00:00+00:00"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class MarkdownReaderBoundaryTest(unittest.TestCase):
    def test_frontmatter_is_top_level_and_keeps_source_offsets(self):
        cases = (
            ("quoted key and CRLF", f'\r\n --- \r\n"doc_link_id": \'{DOC_ID}\' # 注\r\n---\r\n# 題', True, DOC_ID, 4),
            ("first key wins", f"---\ndoc_link_id: {SECTION_ID}\ndoc_link_id: {DOC_ID}\n---\n# 題", True, SECTION_ID, 4),
            ("nested key", f"---\nouter:\n  doc_link_id: {DOC_ID}\n---\n# 題", True, None, 4),
            ("unclosed", f"---\ndoc_link_id: {DOC_ID}\n\n# 題", False, None, 3),
            ("not at start", "前置き\n\n---\n\n# 題", False, None, 4),
        )
        for name, text, present, dlid, heading_line in cases:
            with self.subTest(name=name):
                document = markdown_reader.read_document(text)
                self.assertEqual(
                    (document.frontmatter.present, document.frontmatter.doc_link_id),
                    (present, dlid),
                )
                self.assertEqual(
                    [heading.start_line for heading in document.headings], [heading_line]
                )

    def test_id_formats_at_document_heading_and_reference_boundaries(self):
        cases = (
            (DOC_ID, True),
            (SECTION_ID, True),
            ("DL-0123ab", False),
            ("DLID-0123456789AB", False),
            ("dl-0123a", False),
            ("dl-0123abc", False),
            ("DLID-0123ab", False),
            ("dl-0123456789ab", False),
            ("dl-0123il", False),
            ("d~0123ab", False),
        )
        for value, valid in cases:
            with self.subTest(value=value):
                expected = value if valid else None
                document = markdown_reader.read_document(
                    f"---\ndoc_link_id: {value}\n---\n"
                    f"# コメント<!-- {value} -->\n# 平文 {value}\n\n"
                    f'[r]: file.md "{value}"\n'
                )
                self.assertEqual(document.frontmatter.doc_link_id, expected)
                self.assertEqual(
                    [heading.section_id for heading in document.headings], [expected, expected]
                )
                self.assertEqual(document.references[0].dlid, expected)

        for value in ("null", f"[{DOC_ID}]", f"|\n  {DOC_ID}", f'"{DOC_ID}'):
            with self.subTest(frontmatter_value=value):
                document = markdown_reader.read_document(f"---\ndoc_link_id: {value}\n---\n")
                self.assertIsNone(document.frontmatter.doc_link_id)

    def test_commonmark_heading_shapes_and_legacy_anchors(self):
        cases = (
            (f"  ## 題<!-- {DOC_ID} --> ###\n", 2, 1, DOC_ID, "題", "題", "題"),
            (f"## 題 <!-- {DOC_ID} -->\n", 2, 1, DOC_ID, "題", "題-", "題"),
            (f"題 {SECTION_ID}\n===\n", 1, 2, SECTION_ID, "題", f"題-{SECTION_ID.lower()}", "題"),
            (f"Line one\nLine two<!-- {DOC_ID} -->\n---\n", 2, 3, DOC_ID, "Line one\nLine two", "line-oneline-two", "line-oneline-two"),
            (f"> ### 引用<!-- {DOC_ID} -->\n", 3, 1, DOC_ID, "引用", "引用", "引用"),
            (f"- #### 項目 {DOC_ID}\n", 4, 1, DOC_ID, "項目", f"項目-{DOC_ID}", "項目"),
            ("###### **Bold** `CODE` [Link](a.md) ![Img alt](i.png) &amp;\n", 6, 1, None,
             "**Bold** `CODE` [Link](a.md) ![Img alt](i.png) &amp;", "bold-code-link-img-alt-", "bold-code-link-img-alt-"),
        )
        for text, level, end, dlid, display, anchor, before in cases:
            with self.subTest(text=text):
                (heading,) = markdown_reader.read_document(text).headings
                self.assertEqual(
                    (heading.level, heading.start_line, heading.end_line), (level, 0, end)
                )
                markup = (
                    f"<!-- {dlid} -->" if dlid and "<!--" in text else (dlid or "")
                )
                self.assertEqual(
                    (heading.section_id, heading.id_markup, heading.text_without_id),
                    (dlid, markup, display),
                )
                self.assertEqual((heading.anchor, heading.anchor_before_id), (anchor, before))

    def test_nonterminal_or_literal_markup_is_not_a_section_id(self):
        for text in (
            f"# 題\n\n<!-- {DOC_ID} -->\n",
            f"# 題 `<!-- {DOC_ID} -->`\n",
            f"# 題 \\<!-- {DOC_ID} -->\n",
            f"# 題 <!-- {DOC_ID} --> 後続\n",
            f"# 題 <!-- 注: {DOC_ID} -->\n",
            f"# 題 {DOC_ID} 後続\n",
            f"# 題{DOC_ID}\n",
        ):
            with self.subTest(text=text):
                (heading,) = markdown_reader.read_document(text).headings
                self.assertIsNone(heading.section_id)
                self.assertEqual(heading.id_markup, "")

    def test_fenced_indented_and_html_blocks_do_not_take_anchor_numbers(self):
        hidden = f'# Foo <!-- {DOC_ID} -->\n[r]: hidden.md "{DOC_ID}"\n'
        for opener, body, closer in (
            ("````md\n", hidden + "```\n# Foo\n", "````\n"),
            ("~~~\n", hidden + "```\n# Foo\n", "~~~\n"),
            ("", "".join(f"    {line}\n" for line in hidden.splitlines()), ""),
            ("<div>\n", hidden, "</div>\n"),
            ("<!--\n", hidden.replace(f" <!-- {DOC_ID} -->", ""), "-->\n"),
        ):
            with self.subTest(opener=opener):
                text = f"# Foo\n\n{opener}{body}{closer}\n#nospace\n\n####### Foo\n\n# Foo\n"
                document = markdown_reader.read_document(text)
                self.assertEqual([heading.anchor for heading in document.headings], ["foo", "foo-1"])
                self.assertEqual(document.references, ())

        unclosed = markdown_reader.read_document(f"# Foo\n\n````\n```\n{hidden}")
        self.assertEqual([heading.anchor for heading in unclosed.headings], ["foo"])
        self.assertEqual(unclosed.references, ())

    def test_anchor_character_rules_and_collision_order(self):
        for title, expected in (
            ("日本語　見出し（注）：Ünï。", "日本語見出し注ünï"),
            ("a–b—c - snake_case", "abc---snake_case"),
            ("Ⓐ ⓪ Ⅻ x² 😀", "ⓐ--ⅻ-x-"),
        ):
            with self.subTest(title=title):
                (heading,) = markdown_reader.read_document(f"# {title}\n").headings
                self.assertEqual(heading.anchor, expected)

        headings = markdown_reader.read_document(
            f"# Foo\n# Foo<!-- {DOC_ID} -->\n# Foo-1\n# Foo 1\n# Foo {SECTION_ID}\n"
        ).headings
        self.assertEqual(
            [(heading.anchor, heading.anchor_before_id) for heading in headings],
            [("foo", "foo"), ("foo-1", "foo-1"), ("foo-1-1", "foo-1-1"),
             ("foo-1-2", "foo-1-2"), (f"foo-{SECTION_ID.lower()}", "foo-2")],
        )


class FormalReferenceBoundaryTest(unittest.TestCase):
    def test_normalization_first_definition_and_source_order(self):
        document = markdown_reader.read_document(
            "---\ntitle: 題\n---\n\n"
            "[表記][foo bar] [FOO\tBAR][] [Foo Bar] [ẞ] [Ｆoo bar] [未定義]\n\n"
            f"[  Foo   Bar  ]: <./日本 語.md?mode=1#Sec%23Two>\n  '{RECORD} {DOC_ID}'\n"
            f'[foo bar]: duplicate.md "{OTHER_ID}"\n'
            f'[SS]: ./a\\_b&amp;c%3Fd.md "注&amp;\\* &#48;123456789ab {SECTION_ID}"\n'
            f'[self]: ?mode=1#概要 "{OTHER_ID}"\n'
        )
        self.assertEqual(
            [(d.label, d.start_line, d.end_line) for d in document.references],
            [("FOO BAR", 6, 8), ("SS", 9, 10), ("SELF", 10, 11)],
        )
        self.assertEqual(
            [link.reference_label for link in document.links],
            ["FOO BAR", "FOO BAR", "FOO BAR", "SS"],
        )
        self.assertEqual(document.references[1].title, f"注&* {RECORD} {SECTION_ID}")
        self.assertEqual(
            references.extract_from_document(document),
            (
                references.FormalReference(DOC_ID, RECORD, "FOO BAR", "./日本 語.md", "Sec#Two", 6),
                references.FormalReference(SECTION_ID, RECORD, "SS", "./a_b&c?d.md", None, 9),
                references.FormalReference(OTHER_ID, None, "SELF", "", "概要", 10),
            ),
        )

    def test_only_local_definitions_with_a_terminal_dlid_are_formal(self):
        for name, text in (
            ("no title", "[r]: b.md\n"),
            ("DLID not last", f'[r]: b.md "{DOC_ID} 注"\n'),
            ("inline", f'[r](b.md "{DOC_ID}")\n'),
            ("image", f'![r](b.md "{DOC_ID}")\n'),
            ("autolink", "<https://example.com/>\n"),
            ("HTML anchor", f'<a href="b.md" title="{DOC_ID}">題</a>\n'),
            ("scheme", f'[r]: https://example.com/b.md "{DOC_ID}"\n'),
            ("mailto", f'[r]: mailto:a@example.com "{DOC_ID}"\n'),
            ("malformed destination", f'[r]: b c.md "{DOC_ID}"\n'),
            ("undefined label", "[題][r]\n"),
            ("shadowed formal definition", f'[r]: first.md\n[R]: second.md "{DOC_ID}"\n'),
        ):
            with self.subTest(name=name):
                self.assertEqual(references.extract_references(text), ())

    def test_only_immediately_preceding_twelve_lowercase_hex_chars_are_recorded(self):
        for prefix, expected in (
            ("", None), (f"{RECORD} ", RECORD), (f"注 {RECORD}\t", RECORD),
            (f"{RECORD.upper()} ", None), (f"{RECORD[:-1]} ", None),
            (f"{RECORD}0 ", None), (f"{sha('本文')} ", None),
            (f"{RECORD} 注 ", None), ("g123456789ab ", None),
        ):
            with self.subTest(prefix=prefix):
                (reference,) = references.extract_references(f'[r]: b.md# "{prefix}{DOC_ID}"\n')
                self.assertEqual((reference.dlid, reference.recorded_hash, reference.fragment), (DOC_ID, expected, ""))


class ContentHashBoundaryTest(unittest.TestCase):
    def test_document_excludes_only_recognized_first_definition_lines(self):
        head = f"---\r\ndoc_link_id: {DOC_ID}\r\n---\r\n# 題\r\n\r\n"
        retained = (
            f'[R]: duplicate.md "{OTHER_ID}"\r\n\r\n'
            f'[表示](b.md "{DOC_ID}")\r\n\r\n'
            f'~~~\r\n[r]: code.md "{DOC_ID}"\r\n~~~\r\n'
            '[bad]: unescaped space.md "題"\r\n'
        )
        for definition in (
            "[r]: a.md\r\n",
            f'[r]: <a b.md> "{RECORD} {DOC_ID}"\r\n',
            f"[r]: a.md '{SECTION_ID}'\r\n",
            "[r]: https://example.com/ (注)\r\n",
            f'[r]:\r\n  a.md\r\n  "{OTHER_ID}"\r\n',
        ):
            with self.subTest(definition=definition):
                self.assertEqual(
                    content_hash.document_content_hash(head + definition + retained),
                    sha(head + retained),
                )

    def test_hashes_raw_bytes_and_record_matches_only_full_hash_prefix(self):
        for text in ("", "e\u0301\n", "é\n", "é\r", "é\r\n", "é"):
            with self.subTest(text=text):
                digest = content_hash.document_content_hash(text)
                self.assertEqual(digest, sha(text))
                self.assertEqual(content_hash.title_value(digest), digest[:12])
                self.assertTrue(content_hash.record_matches(digest[:12], digest))
                for invalid in (None, digest, digest[:11], digest[:12].upper()):
                    self.assertFalse(content_hash.record_matches(invalid, digest))

    def test_section_hashes_include_descendants_but_exclude_siblings_and_preamble(self):
        preamble = "---\r\ntitle: 題\r\n---\r\n前置き\r\n\r\n"
        parent = "# 親\r\n本文\r\n\r\n"
        child = f"子<!-- {DOC_ID} -->\r\n---\r\n子の本文\r\n\r\n"
        grandchild = "### 孫\r\n孫の本文\r\n\r\n"
        sibling = "## 同階層\r\n本文\r\n"
        next_parent = "# 次の親\r\n末尾\r\n\r\n"
        definition = f'[r]: b.md\r\n  "{RECORD} {SECTION_ID}"\r\n'
        raw_parts = (parent + child + grandchild + sibling, child + grandchild, grandchild, sibling, next_parent)
        expected = [sha(part) for part in raw_parts]
        text = preamble + parent + child + grandchild + definition + sibling + next_parent
        document = markdown_reader.read_document(text)
        self.assertEqual(
            [(h.start_line, h.end_line, h.section_end_line) for h in document.headings],
            [(5, 6, 19), (8, 10, 17), (12, 13, 17), (17, 18, 19), (19, 20, 22)],
        )
        self.assertEqual(content_hash.section_content_hashes(text), expected)
        for before, after, changed in (
            ("前置き", "別の前置き", []),
            ("孫の本文", "孫の別の本文", [0, 1, 2]),
            ("同階層", "別の同階層", [0, 3]),
            ("末尾", "別の末尾", [4]),
            (definition, f"[r]: other.md ({OTHER_ID})\r\n", []),
            (next_parent, next_parent + definition.replace("[r]", "[s]"), []),
        ):
            with self.subTest(before=before):
                found = content_hash.section_content_hashes(text.replace(before, after))
                self.assertEqual([i for i, (a, b) in enumerate(zip(expected, found, strict=True)) if a != b], changed)
        self.assertEqual(content_hash.section_content_hashes(preamble), [])


class ReferenceCheckBoundaryTest(unittest.TestCase):
    def setUp(self):
        temp = ROOT / ".temp"
        temp.mkdir(exist_ok=True)
        work = tempfile.TemporaryDirectory(dir=temp)
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.paths = set()

    def write(self, name, text, *, in_scope=True):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
        if in_scope:
            self.paths.add(name)

    def check(self, destination, dlid=DOC_ID):
        (reference,) = references.extract_references(f'[r]: {destination} "{RECORD} {dlid}"\n')
        return reference_check.check_reference(
            self.root, "docs/source.md", reference, checked_at=WHEN,
            scanner=reference_check.DirectoryScanner(self.root, self.paths),
        )

    def test_match_fragment_or_path_mismatch(self):
        self.write(
            "docs/題 1.md",
            f"---\ndoc_link_id: {DOC_ID}\n---\n"
            f"## 概要 {SECTION_ID}\n\n## 別節\n\n"
            '<a id="Explicit"></a>\n\n文中の <a name="legacy"></a>\n\n'
            '```\n<a id="code"></a>\n```\n',
        )
        anchor = f"概要-{SECTION_ID.lower()}"
        cases = (
            ("?view=1#Explicit", DOC_ID, "match", "document", None),
            ("#legacy", DOC_ID, "match", "document", None),
            ("#別節", DOC_ID, "match", "document", None),
            ("#explicit", DOC_ID, "fragment_mismatch", "document", None),
            ("#code", DOC_ID, "fragment_mismatch", "document", None),
            (f"#{anchor}", SECTION_ID, "match", "section", None),
            ("#", SECTION_ID, "match", "section", None),
            ("#概要", SECTION_ID, "fragment_mismatch", "section", anchor),
            ("#別節", SECTION_ID, "fragment_mismatch", "section", anchor),
            ("#Explicit", SECTION_ID, "fragment_mismatch", "section", anchor),
        )
        for suffix, dlid, status, kind, current_anchor in cases:
            with self.subTest(suffix=suffix, dlid=dlid):
                result = self.check("題%201.md" + suffix, dlid)
                self.assertEqual(
                    (result.status, result.target_kind, result.current_anchor),
                    (status, kind, current_anchor),
                )
                self.assertEqual(result.current_path, "docs/題 1.md")

        result = self.check("stale.md#wrong", SECTION_ID)
        self.assertEqual(
            (result.status, result.resolved_path, result.current_path),
            ("path_mismatch", "docs/stale.md", "docs/題 1.md"),
        )
        self.assertIsNone(result.current_anchor)
        self.assertEqual((result.directory, result.checked_at), ("docs", WHEN))

    def test_resolution_distinguishes_scope_from_invalid_destinations(self):
        self.write("docs/source.md", f"---\ndoc_link_id: {OTHER_ID}\n---\n# 題\n")
        self.write("docs/unindexed.md", f"---\ndoc_link_id: {DOC_ID}\n---\n", in_scope=False)
        self.write("docs/other.md", "# ID なし\n")
        self.write("docs/bad.md", b"\xff")
        for destination, dlid, status, absent, unresolved in (
            ("#題", OTHER_ID, "match", None, None),
            ("unindexed.md", DOC_ID, "absent", "outside_scope", None),
            ("other.md", DOC_ID, "absent", "not_found", None),
            ("../../outside.md", DOC_ID, "unresolved", None, "outside_root"),
            ("/absolute.md", DOC_ID, "unresolved", None, "outside_root"),
            ("other.txt", DOC_ID, "unresolved", None, "not_markdown"),
        ):
            with self.subTest(destination=destination):
                result = self.check(destination, dlid)
                self.assertEqual(
                    (result.status, result.absent_reason, result.unresolved_reason),
                    (status, absent, unresolved),
                )
                if status != "unresolved":
                    self.assertEqual(result.unreadable_files, ("docs/bad.md",))
                    self.assertEqual(result.scanned_file_count, 2)

    def test_duplicate_hits_are_ambiguous_even_with_exact_path_or_fragment(self):
        for name, colocated, extra, duplicate_paths in (
            ("two sections in one file", True, f"## 別節 {SECTION_ID}\n", ("docs/target.md",)),
            ("document ID and section ID", True, f"---\ndoc_link_id: {SECTION_ID}\n---\n", ("docs/target.md",)),
            ("two files", False, f"## 別節 {SECTION_ID}\n", ("docs/sub/copy.md", "docs/target.md")),
        ):
            with self.subTest(name=name):
                first = f"## 概要<!-- {SECTION_ID} -->\n"
                self.write("docs/target.md", extra + first if colocated else first)
                if not colocated:
                    self.write("docs/sub/copy.md", extra)
                result = self.check("target.md#概要", SECTION_ID)
                self.assertEqual((result.status, result.duplicate_paths), ("duplicate", duplicate_paths))
                self.assertIsNone(result.current_path)
                self.assertIsNone(result.target_kind)

    def test_relocation_uses_only_explicit_index_and_refuses_ambiguous_hits(self):
        self.write("docs/target.md", "# ID なし\n")
        self.write("archive/target.md", f"## 概要<!-- {SECTION_ID} -->\n")
        self.write("archive/copy.md", f"---\ndoc_link_id: {SECTION_ID}\n---\n")
        absent = self.check("target.md", SECTION_ID)
        self.assertEqual(absent.status, "absent")
        for paths, status, current_path, duplicates in (
            ([], "absent", None, ()),
            (["archive/target.md"], "path_mismatch", "archive/target.md", ()),
            (["archive/target.md", "archive/copy.md"], "duplicate", None,
             ("archive/copy.md", "archive/target.md")),
        ):
            with self.subTest(paths=paths):
                index = reference_check.build_index(self.root, paths)
                relocated = reference_check.relocate(absent, index)
                self.assertEqual(
                    (relocated.status, relocated.current_path, relocated.duplicate_paths),
                    (status, current_path, duplicates),
                )
                self.assertEqual(
                    (relocated.resolved_path, relocated.directory), ("docs/target.md", "docs")
                )


if __name__ == "__main__":
    unittest.main()
