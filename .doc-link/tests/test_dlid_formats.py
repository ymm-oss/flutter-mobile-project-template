"""DLID の書式と衝突時の引き直しを検証する。"""

import sys
import unittest
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".doc-link" / "scripts"))

from doc_link import dlid_writer, embed_plan
from doc_link.dlid import issue_dlid
from doc_link.markdown_reader import (
    find_dlid_at_end, find_heading_dlid, is_dlid, read_document, split_destination, strip_dlids,
)


class DlidFormatsTest(unittest.TestCase):
    def setUp(self):
        area = ROOT / ".doc-link" / "local" / "tests"
        area.mkdir(parents=True, exist_ok=True)
        self.root = Path(self.enterContext(TemporaryDirectory(dir=area)))

    def test_exact_formats(self):
        self.assertTrue(is_dlid("DLID-000000000001"))
        self.assertTrue(is_dlid("dl-7k3m2x"))
        for value in ("d~7k3m2x", "dl-7k3m2", "dl-7k3m2xx", "dl-7K3m2x", "dl-7k3m2o", "DLID-000001"):
            self.assertFalse(is_dlid(value), value)
        with self.assertRaises(ValueError):
            issue_dlid("unknown")

    def test_both_formats_retry_used_ids_without_touching_other_files(self):
        for spelling, prefix, digits in (("long", "DLID-", 12), ("short", "dl-", 6)):
            with self.subTest(spelling=spelling):
                def value(number):
                    return prefix + str(number).zfill(digits)

                target = f"# 対象 {value(2)}\n\n## 未付与の見出し\n"
                other = f"---\ndoc_link_id: {value(1)}\n---\n\n# 付与対象外\n"
                (self.root / "target.md").write_text(target, encoding="utf-8")
                (self.root / "other.md").write_text(other, encoding="utf-8")
                # 対象外の文書 ID、対象内の見出し ID、同じ計画で採用済みの ID に順に衝突する。
                with patch("doc_link.dlid.secrets.randbits", side_effect=[1, 2, 3, 3, 4]) as rng:
                    plan = embed_plan.build_plan(
                        self.root, ["target.md"], issue=partial(issue_dlid, spelling),
                        reserved_files=["other.md", "target.md"],
                    )
                self.assertEqual([item.dlid for item in plan.items], [value(3), value(4)])
                self.assertTrue(all(item.path == "target.md" for item in plan.items))
                self.assertFalse(plan.duplicates)
                self.assertEqual(rng.call_count, 5)
                rng.assert_called_with(digits * 5)

    def test_persistent_collision_fails_without_writing(self):
        path = self.root / "target.md"
        text = "# 見出し dl-000001\n"
        path.write_text(text, encoding="utf-8")
        with patch("doc_link.dlid.secrets.randbits", return_value=1) as rng:
            with self.assertRaises(embed_plan.PlanFailure) as failure:
                embed_plan.build_plan(self.root, ["target.md"])
        self.assertEqual(rng.call_count, 100)
        self.assertEqual(failure.exception.kind, embed_plan.FAILURE_ISSUANCE)
        self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_find_and_strip_share_both_formats(self):
        long_id, short_id = "DLID-000000000001", "dl-7k3m2x"
        for value in (long_id, short_id):
            with self.subTest(value=value):
                self.assertEqual(find_dlid_at_end(f"見出し\t{value}  "), value)
                self.assertIsNone(find_dlid_at_end(f"見出し{value}"))
                self.assertIsNone(find_dlid_at_end(f"{value} 本文"))
        self.assertEqual(strip_dlids(f"A {long_id} B {short_id}"), "A  B ")
        embedded = f"A{long_id} {short_id}Z {short_id}0"
        self.assertEqual(strip_dlids(embedded), embedded)
        self.assertEqual(strip_dlids(f"({short_id})"), "()")

    def test_last_issue_attempt_can_succeed(self):
        (self.root / "target.md").write_text(
            "---\ndoc_link_id: dl-000001\n---\n# Example\n", encoding="utf-8",
        )
        with patch("doc_link.dlid.secrets.randbits", side_effect=[1] * 99 + [2]) as rng:
            plan = embed_plan.build_plan(self.root, ["target.md"])
        self.assertEqual([item.dlid for item in plan.items], ["dl-000002"])
        self.assertEqual(rng.call_count, 100)

    def test_heading_text_without_id(self):
        long_id, short_id = issue_dlid("long"), issue_dlid("short")
        document = read_document(f"# Example {long_id}\n## {short_id}\n## Another heading\n")
        self.assertEqual(
            [heading.text_without_id for heading in document.headings],
            ["Example", "", "Another heading"],
        )

    def test_heading_comments_and_legacy_ids_can_coexist(self):
        source = (
            "# 概要<!-- dl-000001 --> ##\n"
            "## 概要 <!-- DLID-000000000002 -->\n"
            "## 旧形式 dl-000003\n"
            "## `<!--dl-000004-->`\n"
            "## <!--dl-000005--> 本文\n"
        )
        headings = read_document(source).headings
        self.assertEqual(
            [h.section_id for h in headings],
            ["dl-000001", "DLID-000000000002", "dl-000003", None, None],
        )
        self.assertEqual([h.anchor for h in headings[:3]], ["概要", "概要-", "旧形式-dl-000003"])
        self.assertEqual(headings[0].text_without_id, "概要")
        self.assertEqual(find_heading_dlid("題 > 概要<!-- dl-000001 --> ##"), "dl-000001")
        self.assertEqual(find_heading_dlid("題 > 概要 <!-- dl-000001 --> ##"), "dl-000001")
        self.assertIsNone(find_heading_dlid("題 > `<!--dl-000004-->`"))

    def test_embedding_adds_compact_comments_without_migrating_legacy_headings(self):
        path = self.root / "example.md"
        path.write_text(
            "---\ndoc_link_id: dl-000001\n---\n"
            "# Old comment <!-- dl-000002 -->\n"
            "## Old suffix DLID-000000000003\n"
            "## New ##\n",
            encoding="utf-8",
        )
        plan = embed_plan.build_plan(self.root, [path.name])
        item, = plan.items
        result = dlid_writer.apply_plan(self.root, plan)
        self.assertFalse(result.failed)
        self.assertEqual(
            path.read_text(encoding="utf-8"),
            "---\ndoc_link_id: dl-000001\n---\n"
            "# Old comment <!-- dl-000002 -->\n"
            "## Old suffix DLID-000000000003\n"
            f"## New<!-- {item.dlid} --> ##\n",
        )

    def test_query_is_split_before_decoding_the_path(self):
        self.assertEqual(split_destination("a%3Fb.md?view=1#概要"), ("a?b.md", "概要"))
        self.assertEqual(split_destination("?view=1#概要"), ("", "概要"))

    def test_edit_before_replace_is_preserved_and_other_documents_are_written(self):
        original = b"# Example\n"
        edited = original + b"\nNew text\n"
        path = self.root / "example.md"
        path.write_bytes(original)
        other = self.root / "other.md"
        other.write_bytes(original)
        plan = embed_plan.build_plan(self.root, [path.name, other.name])
        chmod = dlid_writer.os.chmod

        def save_before_replace(temporary, mode):
            chmod(temporary, mode)
            if path.read_bytes() == original:
                path.write_bytes(edited)

        with patch.object(dlid_writer.os, "chmod", side_effect=save_before_replace):
            result = dlid_writer.apply_plan(self.root, plan)
        failure, = result.failed
        self.assertEqual(failure.path, path.name)
        self.assertFalse(failure.reverted)
        self.assertIn("上書きしなかった", failure.cause)
        self.assertEqual(path.read_bytes(), edited)
        self.assertNotEqual(other.read_bytes(), original)
        self.assertEqual(list(self.root.rglob("embed_*.tmp")), [])

    def test_edit_before_rollback_is_preserved(self):
        path = self.root / "example.md"
        path.write_bytes(b"# Example\n")
        plan = embed_plan.build_plan(self.root, [path.name])
        edited = b"\xff\n"
        verify = dlid_writer._verify_file

        def save_before_verification(*args):
            path.write_bytes(edited)
            return verify(*args)

        with patch.object(dlid_writer, "_verify_file", side_effect=save_before_verification):
            result = dlid_writer.apply_plan(self.root, plan)
        failure, = result.failed
        self.assertFalse(failure.reverted)
        self.assertIn("現在の内容を残した", failure.cause)
        self.assertEqual(path.read_bytes(), edited)
        self.assertEqual(list(self.root.rglob("embed_*.tmp")), [])

    def test_scoped_batch_rolls_back_ids_when_a_selected_document_cannot_be_written(self):
        first = self.root.resolve() / "first.md"
        second = self.root.resolve() / "second.md"
        first.write_bytes(b"# First\n")
        second.write_bytes(b"# Second\n")
        originals = first.read_bytes(), second.read_bytes()
        plan = embed_plan.build_plan(self.root, [first.name, second.name])
        atomic_write = dlid_writer._atomic_write

        def fail_second(root, path, data, *, expected):
            if path == second:
                raise OSError("書き込み失敗")
            return atomic_write(root, path, data, expected=expected)

        with patch.object(dlid_writer, "_atomic_write", side_effect=fail_second) as write:
            result = dlid_writer.apply_scoped_plan(
                self.root, plan, targets=[first.name, second.name],
            )
        self.assertFalse(result.succeeded)
        self.assertEqual([call.args[1] for call in write.call_args_list], [first, second, first])
        self.assertEqual((first.read_bytes(), second.read_bytes()), originals)

    def test_failed_verification_restores_unchanged_written_bytes(self):
        path = self.root / "example.md"
        original = b"# Example\n"
        path.write_bytes(original)
        plan = embed_plan.build_plan(self.root, [path.name])
        with patch.object(dlid_writer, "_verify_file", return_value=["検証失敗"]):
            result = dlid_writer.apply_plan(self.root, plan)
        failure, = result.failed
        self.assertTrue(failure.reverted)
        self.assertEqual(path.read_bytes(), original)
