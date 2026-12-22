"""機械索引の比較・公開・再試行と、読み書きする範囲の境界を検証する。"""

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".doc-link" / "scripts"))

from doc_link import dlid_index, dlid_index_check, scope_registry, state_store
from doc_link.cli import check_impact, resolve_dlid
from doc_link.content_hash import document_content_hash, title_value
from doc_link.reference_check import DirectoryScanner
from doc_link.target_spec import TargetSpec


DOC_A, DOC_B, DOC_C = "dl-000001", "dl-000002", "dl-000003"
SECTION, OLD_SECTION = "dl-000011", "dl-000012"
A, B, C = "docs/a.md", "docs/b.md", "other/c.md"
SKILL = "index-dlid"


class IndexStateBoundaryTest(unittest.TestCase):
    def setUp(self):
        area = ROOT / ".doc-link" / "local" / "tests"
        area.mkdir(parents=True, exist_ok=True)
        self.root = Path(self.enterContext(TemporaryDirectory(dir=area))).resolve()

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
        return path

    def document(self, path, doc_id, body="# 文書\n"):
        text = f"---\ndoc_link_id: {doc_id}\n---\n\n{body}"
        self.write(path, text)
        return text

    def record_path(self, doc_id):
        return state_store.dlid_record_path(self.root, doc_id)

    def load(self, doc_id):
        return state_store.load_dlid_record(self.root, doc_id)

    def spec(self, *files, key="main"):
        return TargetSpec(key=key, paths=files)

    def build(self, *files, key="main"):
        return dlid_index.build(self.root, SKILL, self.spec(*files, key=key), files)

    def check(self, *files):
        return dlid_index_check.check_dlid_index(self.root, self.spec(*files))

    def impact(self, *files):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = check_impact.execute_scoped(self.root, [self.spec(*files)], "main")
        return code, json.loads(stdout.getvalue())

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def assert_no_state_temp_files(self):
        self.assertEqual(list(self.root.joinpath(*state_store.TEMP_ROOT).rglob("state_*.tmp")), [])

    def test_legacy_record_is_not_a_baseline_and_is_rebuilt_from_markdown(self):
        text = self.document(A, DOC_A, f"# 現在<!-- {SECTION} -->\n\n現在の本文\n")
        old = {
            "doc_link_id": DOC_A, "path": "docs/old.md", "title": "旧タイトル",
            "applied_hash": "0" * 64, "content_hash": "1" * 64,
            "sections": [{"section_id": OLD_SECTION, "heading": "旧節",
                          "position": 0, "content_hash": "2" * 64}],
            "references": [], "last_check": {"result": "failure"}, "summary": ["旧要約"],
        }
        self.write(self.record_path(DOC_A), json.dumps(old))
        before = self.snapshot()
        with self.assertRaises(state_store.StateStoreError) as error:
            self.load(DOC_A)
        self.assertEqual(error.exception.kind, state_store.KIND_LEGACY)
        self.assertEqual(state_store.load_all_dlid_records(self.root), [])
        self.assertIsNone(dlid_index.recorded_path(self.root, DOC_A))
        result = self.check(A)
        self.assertEqual(result.status, dlid_index_check.STATUS_NOT_BUILT)
        change, = result.documents
        self.assertEqual((change.kinds, change.old_path, change.old_hash), (("new",), None, None))
        self.assertEqual(self.snapshot(), before)

        rebuilt = self.build(A)
        self.assertTrue(rebuilt.written)
        self.assertTrue(rebuilt.changes.first_build)
        section, = rebuilt.changes.sections
        self.assertEqual((section.section_id, section.kinds), (SECTION, ("added",)))
        saved = self.load(DOC_A)
        self.assertEqual(saved["path"], A)
        self.assertEqual(saved["indexed_hash"], document_content_hash(text))
        self.assertEqual(saved["last_check"], {"result": "success"})
        self.assertEqual([entry["section_id"] for entry in saved["sections"]], [SECTION])
        self.assertTrue(saved.keys().isdisjoint({"applied_hash", "content_hash", "title", "summary"}))
        self.assertEqual(self.check(A).status, dlid_index_check.STATUS_UP_TO_DATE)

    def test_recording_a_move_preserves_the_last_indexed_facts(self):
        original = self.document(A, DOC_A, f"# Before<!-- {SECTION} -->\n")
        self.build(A)
        old = self.load(DOC_A)
        (self.root / A).rename(self.root / B)
        revised = self.document(B, DOC_A, f"# After<!-- {SECTION} -->\n")

        self.assertTrue(dlid_index.record_path(self.root, SKILL, DOC_A, B))
        self.assertEqual(self.load(DOC_A), {**old, "path": B})
        item, = resolve_dlid.resolve(self.root, [DOC_A], {B})["results"]
        self.assertEqual(item["status"], "resolved")
        self.assertEqual(item["content_hash"], title_value(document_content_hash(original)))
        pending = self.check(B)
        self.assertEqual(pending.status, dlid_index_check.STATUS_UPDATE_NEEDED)
        change, = pending.documents
        self.assertEqual(change.kinds, ("content_changed",))
        self.build(B)
        self.assertEqual(self.load(DOC_A)["indexed_hash"], document_content_hash(revised))

    def test_bad_record_bytes_identity_and_nested_schema_are_not_replaced(self):
        self.document(A, DOC_A)
        self.build(A)
        valid = self.load(DOC_A)
        record_path = self.record_path(DOC_A)
        failures = {
            "不正な JSON": b"{",
            "不正な UTF-8": b"\xff",
            "ファイル名との不一致": state_store.serialize({**valid, "doc_link_id": DOC_B}),
            "不正な検査結果": state_store.serialize({**valid, "last_check": {"result": []}}),
        }
        for label, raw in failures.items():
            with self.subTest(label=label):
                record_path.write_bytes(raw)
                before = self.snapshot()
                with self.assertRaises(state_store.StateStoreError) as error:
                    self.load(DOC_A)
                self.assertEqual((error.exception.kind, error.exception.path), ("corrupt", record_path))
                result = self.check(A)
                self.assertEqual(result.status, dlid_index_check.STATUS_UNDETERMINABLE)
                cause, = result.causes
                self.assertEqual((cause.kind, cause.target), ("corrupt", str(record_path)))
                with self.assertRaises(dlid_index.BuildFailure) as error:
                    self.build(A)
                self.assertEqual(error.exception.stage, dlid_index.STAGE_CHANGES)
                self.assertEqual(self.snapshot(), before)

    def test_duplicate_documents_are_all_excluded_without_losing_saved_sections(self):
        self.document(A, DOC_A, f"# 元の節<!-- {SECTION} -->\n")
        self.build(A)
        old = self.record_path(DOC_A).read_bytes()
        self.document(B, DOC_A, "# 複製\n")
        self.document(C, DOC_C)
        missing = "docs/no-id.md"
        self.write(missing, "# ID なし\n")

        result = self.build(A, B, C, missing)
        self.assertEqual(
            {entry.path: (entry.reason, entry.doc_link_id) for entry in result.changes.excluded},
            {A: ("duplicate", DOC_A), B: ("duplicate", DOC_A), missing: ("missing", None)},
        )
        self.assertEqual([item.doc_link_id for item in result.changes.documents], [DOC_C])
        self.assertEqual(result.changes.sections, ())
        self.assertEqual(self.record_path(DOC_A).read_bytes(), old)
        self.assertCountEqual(state_store.list_dlid_ids(self.root), [DOC_A, DOC_C])
        check = self.check(A, B, C, missing)
        self.assertEqual(check.status, dlid_index_check.STATUS_UP_TO_DATE)
        self.assertEqual((check.counts["duplicate_id"], check.counts["missing_id"]), (2, 1))

    def test_duplicate_sections_keep_first_occurrence_per_document(self):
        self.document(A, DOC_A, f"# 最初<!-- {SECTION} -->\n\n# 二番目<!-- {SECTION} -->\n")
        self.document(B, DOC_B, f"# 別の所有文書<!-- {SECTION} -->\n")
        result = self.build(A, B)
        self.assertEqual(result.changes.excluded, ())
        self.assertCountEqual(
            [(change.section_id, change.new.doc_link_id, change.kinds) for change in result.changes.sections],
            [(SECTION, DOC_A, ("added",)), (SECTION, DOC_B, ("added",))],
        )
        for doc_id, heading in [(DOC_A, "最初"), (DOC_B, "別の所有文書")]:
            section, = self.load(doc_id)["sections"]
            self.assertEqual((section["section_id"], section["heading"], section["position"]),
                             (SECTION, heading, 0))
        self.assertEqual(self.check(A, B).sections, ())

    def test_build_uses_other_scope_as_reference_input_without_reading_or_writing_its_record(self):
        self.document(B, DOC_B, f"# Target<!-- {SECTION} -->\n")
        self.build(B, key="references")
        self.document(A, DOC_A, f'# Source\n\nSee [target].\n\n[target]: b.md "{SECTION}"\n')
        self.document(C, DOC_C)
        outside_record = self.record_path(DOC_B)
        outside_record.write_bytes(b"{broken")
        real_read = Path.read_bytes
        reads = set()

        def guarded_read(path):
            self.assertNotIn(path, {outside_record, self.root / C})
            reads.add(path)
            return real_read(path)

        with patch.object(Path, "read_bytes", guarded_read):
            result = self.build(A)
        self.assertIn(self.root / B, reads)
        self.assertEqual(result.reference_summary, {"match": 1})
        reference, = self.load(DOC_A)["references"]
        self.assertEqual((reference["target_doc_id"], reference["target_section_id"]), (DOC_B, SECTION))
        self.assertEqual(reference["check"], {"scope": "docs", "result": "match", "found_path": B})
        self.assertEqual(outside_record.read_bytes(), b"{broken")
        self.assertEqual(self.check(A).status, dlid_index_check.STATUS_UP_TO_DATE)

    def test_redundant_build_does_not_replace_state_when_reference_check_time_changes(self):
        self.document(A, DOC_A, f'# Source\n\nSee [target].\n\n[target]: b.md "{DOC_B}"\n')
        self.document(B, DOC_B)
        with patch.object(dlid_index, "utc_now", return_value="2025-01-01T00:00:00Z"):
            self.assertTrue(self.build(A, B).written)
        before = self.snapshot()
        with (
            patch.object(dlid_index, "utc_now", return_value="2025-01-02T00:00:00Z"),
            patch.object(state_store.os, "replace") as replace,
        ):
            result = self.build(B, A)
        replace.assert_not_called()
        self.assertFalse(result.written)
        self.assertFalse(result.changes.first_build)
        self.assertEqual(result.changes.summary()["documents"]["unchanged"], 2)
        self.assertEqual(result.reference_summary, {"match": 1})
        self.assertIsNone(result.scope_changed)
        self.assertEqual(self.snapshot(), before)

    def test_reference_scan_failure_happens_before_any_publish_and_can_be_retried(self):
        self.document(A, DOC_A, f'# Source\n\nSee [target].\n\n[target]: b.md "{DOC_B}"\n')
        self.document(B, DOC_B)
        before = self.snapshot()
        with patch.object(DirectoryScanner, "scan", side_effect=OSError("scan failed")):
            with self.assertRaises(dlid_index.BuildFailure) as error:
                self.build(A, B)
        self.assertEqual(error.exception.stage, dlid_index.STAGE_REFERENCES)
        problem, = error.exception.problems
        self.assertEqual(problem.field, "references")
        self.assertIn("scan failed", problem.cause)
        self.assertEqual(self.snapshot(), before)
        self.assertTrue(self.build(A, B).written)

    def test_fsync_failure_leaves_no_first_record_scope_or_temporary_file(self):
        self.document(A, DOC_A)
        with patch.object(state_store.os, "fsync", side_effect=OSError("disk")):
            with self.assertRaises(dlid_index.BuildFailure) as error:
                self.build(A)
        self.assertEqual(error.exception.stage, dlid_index.STAGE_PUBLISH)
        problem, = error.exception.problems
        self.assertEqual((problem.doc_link_id, problem.path, problem.field), (DOC_A, A, "record"))
        self.assertIn("disk", problem.cause)
        self.assertEqual(state_store.list_dlid_ids(self.root), [])
        self.assertEqual(state_store.list_scope_keys(self.root), [])
        self.assert_no_state_temp_files()
        self.assertTrue(self.build(A).written)

    def test_partial_publish_keeps_earlier_record_and_old_scope_then_retry_converges(self):
        self.document(A, DOC_A, "# A before\n")
        self.document(B, DOC_B, "# B before\n")
        self.build(A, B)
        self.document(C, DOC_C)
        old_b = self.record_path(DOC_B).read_bytes()
        scope_path = state_store.document_scope_path(self.root, "main")
        old_scope = scope_path.read_bytes()
        new_a = self.document(A, DOC_A, "# A after\n")
        new_b = self.document(B, DOC_B, "# B after\n")
        real_replace = state_store.os.replace
        replaced = []

        def fail_on_b(source, destination):
            self.assertEqual(Path(source).parent, self.root.joinpath(*state_store.TEMP_ROOT, SKILL))
            replaced.append(destination)
            if destination == self.record_path(DOC_B):
                raise OSError("second replace failed")
            return real_replace(source, destination)

        with patch.object(state_store.os, "replace", side_effect=fail_on_b):
            with self.assertRaises(dlid_index.BuildFailure) as error:
                self.build(A, B, C)
        self.assertEqual(error.exception.stage, dlid_index.STAGE_PUBLISH)
        self.assertEqual([item.doc_link_id for item in error.exception.problems], [DOC_B])
        self.assertEqual(replaced, [self.record_path(DOC_A), self.record_path(DOC_B)])
        self.assertEqual(self.load(DOC_A)["indexed_hash"], document_content_hash(new_a))
        self.assertEqual(self.record_path(DOC_B).read_bytes(), old_b)
        self.assertFalse(self.record_path(DOC_C).exists())
        self.assertEqual(scope_path.read_bytes(), old_scope)
        self.assert_no_state_temp_files()

        pending = self.check(A, B, C)
        self.assertEqual(pending.status, dlid_index_check.STATUS_UPDATE_NEEDED)
        self.assertEqual({item.doc_link_id: item.kinds for item in pending.documents},
                         {DOC_B: ("content_changed",), DOC_C: ("new",)})
        with patch.object(state_store.os, "replace", wraps=real_replace) as replace:
            retry = self.build(A, B, C)
        self.assertEqual([call.args[1] for call in replace.call_args_list],
                         [self.record_path(DOC_B), self.record_path(DOC_C), scope_path])
        self.assertTrue(retry.written)
        self.assertEqual(self.load(DOC_B)["indexed_hash"], document_content_hash(new_b))
        self.assertEqual(retry.scope_changed["before"]["paths"], [A, B])
        self.assertEqual(retry.scope_changed["after"]["paths"], [A, B, C])
        self.assertEqual(self.check(A, B, C).status, dlid_index_check.STATUS_UP_TO_DATE)
        self.assert_no_state_temp_files()

    def test_scope_replace_failure_warns_after_publish_and_retry_only_updates_scope(self):
        self.document(A, DOC_A)
        self.document(B, DOC_B)
        self.build(A)
        scope_path = state_store.document_scope_path(self.root, "main")
        old = scope_path.read_bytes()
        real_replace = state_store.os.replace

        def fail_scope(source, destination):
            if destination == scope_path:
                raise OSError("scope replace failed")
            return real_replace(source, destination)

        with patch.object(state_store.os, "replace", side_effect=fail_scope):
            result = self.build(A, B)
        self.assertTrue(result.written)
        self.assertIsNone(result.scope_changed)
        warning, = result.warnings
        self.assertIn("scope replace failed", warning)
        self.assertEqual(scope_path.read_bytes(), old)
        self.assertEqual(scope_registry.resolve(self.root, key="main").files, [A])
        self.assertEqual(self.check(A, B).status, dlid_index_check.STATUS_UP_TO_DATE)
        self.assert_no_state_temp_files()

        retry = self.build(A, B)
        self.assertFalse(retry.written)
        self.assertEqual(retry.scope_changed["before"]["paths"], [A])
        self.assertEqual(retry.scope_changed["after"]["paths"], [A, B])
        self.assertEqual(scope_registry.resolve(self.root, key="main").files, [A, B])

    def test_scope_key_is_encoded_and_persisted_paths_are_revalidated(self):
        key = "../資料"
        self.document(A, DOC_A)
        self.build(A, key=key)
        path = state_store.document_scope_path(self.root, key)
        self.assertEqual(path.parent, self.root / ".doc-link" / "scopes")
        self.assertEqual(list(path.parent.iterdir()), [path])
        self.assertEqual(state_store.list_scope_keys(self.root), [key])
        self.assertEqual(scope_registry.resolve(self.root, key=key).files, [A])
        record = state_store.load_document_scope(self.root, key)
        path.write_bytes(state_store.serialize({**record, "paths": ["../outside.md"]}))

        before = self.snapshot()
        with self.assertRaises(scope_registry.ScopeRegistryError) as error:
            scope_registry.resolve(self.root, [A])
        self.assertEqual(error.exception.kind, state_store.KIND_CORRUPT)
        self.assertIn("../outside.md", str(error.exception))
        with self.assertRaises(dlid_index.BuildFailure) as error:
            self.build(A)
        self.assertEqual(error.exception.stage, dlid_index.STAGE_REFERENCES)
        self.assertEqual(self.snapshot(), before)

    def test_impact_stops_before_enumeration_with_stale_or_corrupt_state(self):
        self.document(A, DOC_A)
        self.build(A)
        self.document(A, DOC_A, "# Changed\n")
        with patch.object(check_impact.impact_candidates, "enumerate_impact") as enumerate_impact:
            code, stale = self.impact(A)
            self.assertEqual((code, stale["status"]), (0, "update_needed"))
            detail = json.loads(Path(stale["detail_path"]).read_bytes())
            self.assertNotIn("changed_documents", detail)
            self.record_path(DOC_A).write_bytes(b"{")
            before = self.snapshot()
            code, failed = self.impact(A)
            self.assertEqual(code, 1)
            self.assertIn(str(self.record_path(DOC_A)), " ".join(failed["errors"]))
            self.assertNotIn("detail_path", failed)
            self.assertEqual(self.snapshot(), before)
        enumerate_impact.assert_not_called()

    def test_resolve_direct_record_does_not_scan_other_records_but_section_resolution_does(self):
        text = self.document(A, DOC_A, f"# 見出し<!-- {SECTION} -->\n")
        self.document(B, DOC_B)
        self.build(A, B)
        other = self.record_path(DOC_B)
        other.write_bytes(b"{")
        before = self.snapshot()

        item, = resolve_dlid.resolve(self.root, [DOC_A, DOC_A], {A, B})["results"]
        self.assertEqual((item["status"], item["path"], item["content_hash"]),
                         ("resolved", A, title_value(document_content_hash(text))))
        with self.assertRaises(state_store.StateStoreError) as error:
            resolve_dlid.resolve(self.root, [SECTION], {A, B})
        self.assertEqual((error.exception.kind, error.exception.path), ("corrupt", other))
        self.assertEqual(self.snapshot(), before)

    def test_resolve_uses_matching_section_owner_and_never_reads_an_external_symlink(self):
        self.document(A, DOC_A, f"# 旧所属<!-- {SECTION} -->\n")
        self.document(B, DOC_B, f"# 現所属<!-- {SECTION} -->\n")
        self.build(A, B)
        external = Path(self.enterContext(TemporaryDirectory(dir=self.root.parent))) / "a.md"
        (self.root / A).rename(external)
        (self.root / A).symlink_to(external)
        real_read = Path.read_bytes

        def guarded_read(path):
            self.assertNotIn(path, {external, self.root / A})
            return real_read(path)

        with patch.object(Path, "read_bytes", guarded_read):
            direct, section = resolve_dlid.resolve(self.root, [DOC_A, SECTION], {A, B})["results"]
            without_owner, = resolve_dlid.resolve(self.root, [SECTION], {A})["results"]
        self.assertEqual((direct["status"], direct["recorded_paths"]), ("not_at_recorded_path", [A]))
        self.assertEqual((section["status"], section["path"], section["content_hash"]),
                         ("resolved", B, title_value(self.load(DOC_B)["sections"][0]["content_hash"])))
        self.assertEqual(without_owner["status"], "not_at_recorded_path")
        self.assertCountEqual(without_owner["recorded_paths"], [A, B])
