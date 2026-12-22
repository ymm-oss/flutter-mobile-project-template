import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".doc-link/scripts"))

from doc_link import dlid, dlid_writer, embed_plan, state_store


class ScopedWriterTest(unittest.TestCase):
    def setUp(self):
        area = ROOT / ".temp"
        area.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=area)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def write(self, name, text):
        path = self.root / name
        path.write_bytes(text.encode("utf-8"))
        return path

    def plan(self, *names):
        ids = iter(f"dl-{number:06d}" for number in range(1, 100))
        return embed_plan.build_plan(self.root, names, issue=ids.__next__)

    def assert_no_temp_files(self):
        area = self.root.joinpath(*state_store.TEMP_ROOT, dlid_writer.SKILL_NAME)
        self.assertEqual(list(area.glob("*")), [])

    def test_exact_bytes_for_newline_and_heading_variants(self):
        cases = {
            "空文書": ("", "---\ndoc_link_id: dl-000001\n---\n"),
            "終端改行なし": (
                "# 見出し",
                "---\ndoc_link_id: dl-000001\n---\n\n# 見出し<!-- dl-000002 -->",
            ),
            "空見出し": (
                "##\n",
                "---\ndoc_link_id: dl-000001\n---\n\n## <!-- dl-000002 -->\n",
            ),
            "複数行の下線見出し": (
                "\n上の行\n下の行  \n=====\n",
                "---\ndoc_link_id: dl-000001\n---\n\n上の行\n下の行<!-- dl-000002 -->  \n=====\n",
            ),
            "引用内の見出しと閉じ記号": (
                "> ## 見出し   ##   \n",
                "---\ndoc_link_id: dl-000001\n---\n\n> ## 見出し<!-- dl-000002 -->   ##   \n",
            ),
            "CRLF と既存のメタデータ": (
                "---\r\n\"doc_link_id\":  \"無効\"  # 注記\r\nother: 1\r\n---\r\n# 見出し\r\n",
                "---\r\n\"doc_link_id\":  dl-000001  # 注記\r\nother: 1\r\n---\r\n"
                "# 見出し<!-- dl-000002 -->\r\n",
            ),
            "CR": (
                "# 見出し\r本文\r",
                "---\rdoc_link_id: dl-000001\r---\r\r# 見出し<!-- dl-000002 -->\r本文\r",
            ),
        }
        for label, (before, after) in cases.items():
            with self.subTest(label=label):
                path = self.write("doc.md", before)
                path.chmod(0o640)
                result = dlid_writer.apply_scoped_plan(self.root, self.plan("doc.md"), targets=["doc.md"])
                self.assertTrue(result.succeeded, result.failed)
                self.assertEqual(path.read_bytes(), after.encode("utf-8"))
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o640)
                again = dlid_writer.apply_scoped_plan(self.root, self.plan("doc.md"), targets=["doc.md"])
                self.assertTrue(again.succeeded, again.failed)
                self.assertEqual(again.written, ())
                self.assertEqual(path.read_bytes(), after.encode("utf-8"))
                self.assert_no_temp_files()

    def test_preflight_leaves_the_entire_batch_unchanged(self):
        for malformed in ("\ufeff# 見出し\n", "\n---\nother: 1\n# 見出し\n", "# 見出し\\\n"):
            with self.subTest(malformed=malformed):
                first = self.write("a.md", "# 対象\n")
                second = self.write("b.md", malformed)
                names = ["a.md", "b.md"]
                result = dlid_writer.apply_scoped_plan(self.root, self.plan(*names), targets=names)
                self.assertFalse(result.succeeded)
                self.assertEqual(result.written, ())
                self.assertEqual([failure.path for failure in result.failed], ["b.md"])
                self.assertEqual(first.read_bytes(), "# 対象\n".encode())
                self.assertEqual(second.read_bytes(), malformed.encode())
                self.assert_no_temp_files()

    def test_stale_plan_does_not_change_any_document(self):
        first = self.write("a.md", "# 対象\n")
        second = self.write("b.md", "# 変更前\n")
        names = ["a.md", "b.md"]
        plan = self.plan(*names)
        second.write_bytes("\n# 変更後\n".encode())
        result = dlid_writer.apply_scoped_plan(self.root, plan, targets=names)
        self.assertFalse(result.succeeded)
        self.assertEqual(result.written, ())
        self.assertEqual(first.read_bytes(), "# 対象\n".encode())
        self.assertEqual(second.read_bytes(), "\n# 変更後\n".encode())
        self.assert_no_temp_files()

    def test_write_failure_rolls_back_first_document_and_can_retry(self):
        first = self.write("a.md", "# 最初\n")
        second = self.write("b.md", "# 次\n")
        original = {path: path.read_bytes() for path in (first, second)}
        names = ["a.md", "b.md"]
        plan = self.plan(*names)
        replace = os.replace

        def fail_second(source, target):
            if target == second:
                # 最初の文書が実際に更新された後で、次の文書が失敗する。
                self.assertNotEqual(first.read_bytes(), original[first])
                raise OSError("テスト用の置き換え失敗")
            return replace(source, target)

        with patch.object(dlid_writer.os, "replace", side_effect=fail_second):
            result = dlid_writer.apply_scoped_plan(self.root, plan, targets=names)
        self.assertFalse(result.succeeded)
        self.assertEqual(result.written, ())
        self.assertEqual([failure.path for failure in result.failed], ["b.md"])
        self.assertEqual({path: path.read_bytes() for path in original}, original)
        self.assert_no_temp_files()

        retried = dlid_writer.apply_scoped_plan(self.root, plan, targets=names)
        self.assertTrue(retried.succeeded, retried.failed)
        self.assertEqual(len(retried.written), 4)
        self.assertEqual(self.plan(*names).items, ())
        self.assert_no_temp_files()

    def test_rollback_does_not_overwrite_concurrent_user_edit(self):
        first = self.write("a.md", "# 最初\n")
        second = self.write("b.md", "# 次\n")
        names = ["a.md", "b.md"]
        plan = self.plan(*names)
        original_second = second.read_bytes()
        replace = os.replace
        user_edit = "\n処理中に追記した本文\n".encode()
        edited = None

        def edit_first_and_fail_second(source, target):
            nonlocal edited
            if target == second:
                edited = first.read_bytes() + user_edit
                first.write_bytes(edited)
                raise OSError("テスト用の置き換え失敗")
            return replace(source, target)

        with patch.object(dlid_writer.os, "replace", side_effect=edit_first_and_fail_second):
            result = dlid_writer.apply_scoped_plan(self.root, plan, targets=names)
        self.assertFalse(result.succeeded)
        self.assertEqual(result.written, ())
        self.assertEqual([(f.path, f.location) for f in result.failed], [
            ("b.md", "DLID の書き込み"), ("a.md", "取り消し"),
        ])
        self.assertEqual(first.read_bytes(), edited)
        self.assertEqual(second.read_bytes(), original_second)
        self.assert_no_temp_files()

    def test_a_plan_cannot_enlarge_the_write_scope(self):
        first = self.write("a.md", "# 対象\n")
        outside = self.write("b.md", "# 対象外\n")
        result = dlid_writer.apply_scoped_plan(
            self.root, self.plan("a.md", "b.md"), targets=["a.md"],
        )
        self.assertFalse(result.succeeded)
        self.assertEqual(result.written, ())
        self.assertEqual(first.read_bytes(), "# 対象\n".encode())
        self.assertEqual(outside.read_bytes(), "# 対象外\n".encode())

    def test_symbolic_alias_to_unselected_file_is_not_writable(self):
        target = self.write("target.md", "# 対象外\n")
        alias = self.root / "alias.md"
        alias.symlink_to(target)
        result = dlid_writer.apply_scoped_plan(self.root, self.plan("alias.md"), targets=["alias.md"])
        self.assertFalse(result.succeeded)
        self.assertEqual(result.written, ())
        self.assertTrue(alias.is_symlink())
        self.assertEqual(target.read_bytes(), "# 対象外\n".encode())

    def test_hard_link_is_rejected_without_breaking_either_path(self):
        target = self.write("target.md", "# 本文\n")
        alias = self.root / "alias.md"
        alias.hardlink_to(target)
        result = dlid_writer.apply_scoped_plan(self.root, self.plan("alias.md"), targets=["alias.md"])
        self.assertFalse(result.succeeded)
        self.assertEqual(result.written, ())
        self.assertTrue(alias.samefile(target))
        self.assertEqual(target.read_bytes(), "# 本文\n".encode())

    def test_issue_at_last_attempt_and_refuse_after_limit_without_writing(self):
        chosen = self.write("target.md", "# 対象\n")
        selected = chosen.read_bytes()
        reserved = self.write("reserved.md", "---\ndoc_link_id: dl-000001\n---\n")
        before = reserved.read_bytes()
        attempts = dlid.MAX_ISSUE_ATTEMPTS
        candidates = iter(["dl-000001"] * (attempts - 1) + ["dl-000002", "dl-000002", "dl-000003"])
        plan = embed_plan.build_plan(
            self.root, ["target.md"], reserved_files=["reserved.md"], issue=candidates.__next__,
        )
        self.assertEqual([(i.path, i.dlid) for i in plan.items], [
            ("target.md", "dl-000002"), ("target.md", "dl-000003"),
        ])
        with self.assertRaises(embed_plan.PlanFailure) as error:
            embed_plan.build_plan(
                self.root, ["target.md"], reserved_files=["reserved.md"],
                issue=lambda: "dl-000001",
            )
        self.assertEqual(error.exception.kind, embed_plan.FAILURE_ISSUANCE)
        self.assertEqual(chosen.read_bytes(), selected)
        self.assertEqual(reserved.read_bytes(), before)
