"""実ファイルを一時プロジェクトに複製し、公開 docs.py だけで操作する。"""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / ".doc-link/scripts/docs.py"
FIXTURE = Path(__file__).resolve().parent / "fixtures/sample-project"
EDGE = "docs/edge"
EDGE_ARGS = ("--key", "edge", "--dirs", EDGE)
RULES = ("--scope", "rules")
SPECS = ("--scope", "specs")
DESIGN = "docs/specs/core/design/core.md"
REQUIREMENTS = "docs/specs/core/requirements/core.md"
PLAN = "docs/specs/core/plan/plan.md"
REFERENCES = "docs/readers/references.md"
LATER = "docs/readers/later.md"
SHORT = rb"dl-[0-9a-hjkmnp-tv-z]{6}"
LONG = rb"DLID-[0-9a-hjkmnp-tv-z]{12}"
NO_WRITES = {"document_ids": 0, "section_ids": 0, "replaced": 0}


def snapshot(root):
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and not path.is_relative_to(root / ".doc-link/local")
    }


class FixtureProjectTest(unittest.TestCase):
    def setUp(self):
        area = ROOT / ".temp"
        area.mkdir(exist_ok=True)
        work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="doc-link-fixture-", dir=area)))
        self.addCleanup(self.assert_fixture_unchanged, snapshot(FIXTURE))
        self.root = work / "sample-project"
        shutil.copytree(FIXTURE, self.root)
        self.env = os.environ.copy()
        for key in ("PYTHONPATH", "PYTHONHOME"):
            self.env.pop(key, None)

    def assert_fixture_unchanged(self, before):
        self.assertEqual(snapshot(FIXTURE), before)

    def cli(self, operation, *args, status=0):
        completed = subprocess.run(
            [sys.executable, "-B", str(CLI), "--project-root", str(self.root), operation, *args],
            cwd=self.root.parent, env=self.env, encoding="utf-8", capture_output=True, timeout=20,
        )
        diagnostics = f"{completed.args!r}\n{completed.stdout}\n{completed.stderr}"
        self.assertNotIn("Traceback", diagnostics)
        self.assertEqual(completed.returncode, status, diagnostics)
        return json.loads(completed.stdout)

    def scope(self, operation, *args, key, status=0):
        result = self.cli(operation, *args, status=status)["scopes"][key]
        self.assertEqual(result["exit_code"], status, result)
        return result

    def detail(self, result):
        path = Path(result["detail_path"])
        self.assertTrue(path.resolve().is_relative_to(self.root.resolve() / ".doc-link/local"))
        return json.loads(path.read_text(encoding="utf-8"))

    def read(self, path):
        return (self.root / path).read_bytes()

    def test_scoped_detection_reports_exact_headings_and_duplicate_locations(self):
        fixed = f"{EDGE}/build/ignored.md"
        (self.root / fixed).parent.mkdir()
        # 固定除外が効かず無効な UTF-8 を読むと、検査は失敗する。
        (self.root / fixed).write_bytes(b"\xff")
        before = snapshot(self.root)

        checked = self.scope("check-dlid", *EDGE_ARGS, key="edge")
        self.assertFalse(checked["clean"])
        self.assertEqual(checked["counts"], {
            "duplicates": 4, "missing_document_id": 4,
            "missing_section_id": 10, "unclosed_frontmatter": 1,
        })
        detail = self.detail(checked)
        self.assertEqual(
            {d["path"]: d["unclosed_frontmatter"] for d in detail["missing_document_id"]},
            {f"{EDGE}/{name}": unclosed for name, unclosed in (
                ("empty.md", False), ("invalid.md", False),
                ("nested/deep.md", False), ("unclosed.md", True),
            )},
        )
        self.assertCountEqual(
            [(s["path"], s["heading"]) for s in detail["missing_section_id"]],
            [(f"{EDGE}/{name}", heading) for name, headings in (
                ("heading-forms.md", ("閉じた ATX 見出し", "Setext の見出し", "Setext の第 2 レベル")),
                ("code-fence.md", ("引用の中の見出し", "リストの中の見出し")),
                ("invalid.md", (
                    "大文字 <!-- DL-S00061 -->", "短すぎる <!-- dl-s006 -->",
                    "文字集合の外 <!-- dl-ilou00 -->", "語の途中 dl-s00062x",
                )),
                ("nested/deep.md", ("深い階層の文書",)),
            ) for heading in headings],
        )
        self.assertEqual(
            {
                d["dlid"]: {(Path(loc["path"]).name, loc["kind"], loc["line"]) for loc in d["locations"]}
                for d in detail["duplicates"]
            },
            {
                "dl-d00014": {("dup-a.md", "document", None), ("dup-b.md", "document", None)},
                "dl-s00040": {("dup-a.md", "section", 5), ("dup-b.md", "section", 5)},
                "dl-d00015": {("same-doc-dup.md", "document", None), ("same-doc-dup.md", "section", 11)},
                "dl-s00051": {("same-doc-dup.md", "section", 7), ("same-doc-dup.md", "section", 9)},
            },
        )
        self.assertEqual(snapshot(self.root), before)

    def test_duplicate_and_unwritable_input_fail_without_partial_changes_then_retry(self):
        before = snapshot(self.root)
        self.assertEqual(before[f"{EDGE}/empty.md"], b"")
        denied = self.scope("embed-dlid", *EDGE_ARGS, key="edge", status=3)
        self.assertEqual(snapshot(self.root), before)
        originals = {
            "dl-d00014": ("dup-a.md", "document", None),
            "dl-s00040": ("dup-a.md", "section", 5),
            "dl-d00015": ("same-doc-dup.md", "document", None),
            "dl-s00051": ("same-doc-dup.md", "section", 7),
        }
        self.assertEqual({d["dlid"] for d in denied["duplicates"]}, set(originals))
        origins = []
        for duplicate in denied["duplicates"]:
            choice, = [loc for loc in duplicate["locations"] if (
                Path(loc["path"]).name, loc["kind"], loc["line"]
            ) == originals[duplicate["dlid"]]]
            origins.extend(("--origin", *choice["origin_args"]))

        unclosed = f"{EDGE}/unclosed.md"
        failed = self.scope("embed-dlid", *EDGE_ARGS, *origins, key="edge", status=4)
        self.assertEqual([item["path"] for item in failed["failed"]], [unclosed])
        self.assertEqual(failed["written_counts"], NO_WRITES)
        self.assertEqual(snapshot(self.root), before)

        selected = (*EDGE_ARGS, "--exclude", unclosed)
        embedded = self.scope("embed-dlid", *selected, *origins, key="edge")
        self.assertEqual(embedded["written_counts"], {
            "document_ids": 4, "section_ids": 13, "replaced": 4,
        })
        after = snapshot(self.root)
        self.assertEqual(
            {path for path in before if before[path] != after[path]},
            {f"{EDGE}/{name}" for name in (
                "code-fence.md", "dup-b.md", "empty.md", "heading-forms.md",
                "invalid.md", "nested/deep.md", "same-doc-dup.md",
            )},
        )
        self.assertRegex(after[f"{EDGE}/empty.md"], rb"\A---\ndoc_link_id: " + SHORT + rb"\n---\n\Z")
        self.assertNotIn(b"dl-d00014", after[f"{EDGE}/dup-b.md"])
        self.assertNotIn(b"dl-s00040", after[f"{EDGE}/dup-b.md"])
        repaired = after[f"{EDGE}/same-doc-dup.md"]
        self.assertEqual(repaired.count(b"dl-d00015"), 1)
        self.assertEqual(repaired.count(b"dl-s00051"), 1)
        self.assertIn("## 1 つ目<!-- dl-s00051 -->".encode(), repaired)
        self.assertTrue(self.scope("check-dlid", "--key", "edge", key="edge")["clean"])
        stale = self.scope("embed-dlid", "--key", "edge", *origins, key="edge", status=1)
        self.assertIn("原本の指定", " ".join(stale["errors"]))
        rerun = self.scope("embed-dlid", "--key", "edge", key="edge")
        self.assertEqual(rerun["written_counts"], NO_WRITES)
        self.assertEqual(snapshot(self.root), after)

    def test_embedding_preserves_heading_syntax_and_exact_file_format(self):
        # Git や Markdown formatter の改行正規化に依存しないよう、実ファイルから派生させる。
        formats = self.root / "docs/formats"
        formats.mkdir()
        heading_forms = self.read(f"{EDGE}/heading-forms.md").replace(b" ##\n", b" ## \t\n")
        fences = self.read(f"{EDGE}/code-fence.md")
        deep = self.read(f"{EDGE}/nested/deep.md")
        derived = {
            "crlf.md": heading_forms.replace(b"\n", b"\r\n"),
            "cr.md": deep.replace(b"\n", b"\r"),
            "no-eol.md": fences.rstrip(b"\n"),
            "bom.md": b"\xef\xbb\xbf" + deep,
        }
        for name, raw in derived.items():
            (formats / name).write_bytes(raw)
        args = ("--key", "formats", "--dirs", "docs/formats")
        before = snapshot(self.root)
        failed = self.scope("embed-dlid", *args, key="formats", status=4)
        self.assertEqual([item["path"] for item in failed["failed"]], ["docs/formats/bom.md"])
        self.assertIn("BOM", failed["failed"][0]["cause"])
        self.assertEqual(snapshot(self.root), before)

        self.cli("config", "--dlid-format", "long")
        self.scope("embed-dlid", *args, "--exclude", "bom.md", key="formats")
        crlf = self.read("docs/formats/crlf.md")
        self.assertRegex(crlf, "## 閉じた ATX 見出し".encode() + rb"<!-- " + LONG + rb" --> ## \t\r\n")
        self.assertRegex(crlf, "Setext の見出し".encode() + rb"<!-- " + LONG + rb" -->\r\n=+\r\n")
        self.assertRegex(crlf, "Setext の第 2 レベル".encode() + rb"<!-- " + LONG + rb" -->\r\n-+\r\n")
        self.assertEqual(re.sub(rb"<!-- " + LONG + rb" -->", b"", crlf), derived["crlf.md"])
        cr = self.read("docs/formats/cr.md")
        self.assertRegex(cr, rb"\A---\rdoc_link_id: " + LONG + rb"\r---\r\r")
        cr_body = re.sub(rb"\A---\rdoc_link_id: " + LONG + rb"\r---\r\r", b"", cr)
        self.assertEqual(re.sub(rb"<!-- " + LONG + rb" -->", b"", cr_body), derived["cr.md"])
        no_eol = self.read("docs/formats/no-eol.md")
        for heading in ("> # 引用の中の見出し", "- # リストの中の見出し"):
            self.assertRegex(no_eol, heading.encode() + rb"<!-- " + LONG + rb" -->\n")
        self.assertEqual(re.sub(rb"<!-- " + LONG + rb" -->", b"", no_eol), derived["no-eol.md"])
        self.assertEqual(self.read("docs/formats/bom.md"), derived["bom.md"])

    def test_link_checks_and_referrers_respect_registered_scope_and_markdown_usage(self):
        args = ("--key", "references", "--paths", REFERENCES)
        before = snapshot(self.root)
        unchecked_target = self.scope("check-links", *args, key="references")
        outside = next(f for f in self.detail(unchecked_target)["findings"] if
                       f["target"] == "../rules/style.md" and f["category"] == "absent")
        self.assertEqual(outside["absent_reason"], "outside_scope")
        self.assertIsNone(outside.get("current_path"))
        self.assertEqual(unchecked_target["summary"]["matched_references"], 0)
        self.assertEqual(snapshot(self.root), before)

        self.scope("index-dlid", *RULES, key="rules")
        before = snapshot(self.root)
        checked = self.scope("check-links", *args, key="references")
        self.assertEqual(checked["summary"]["checked_documents"], 1)
        self.assertEqual(checked["summary"]["matched_references"], 3)
        self.assertEqual(checked["summary"]["findings_by_category"], {
            "absent": 1, "inline_link_with_dlid": 1, "link_without_dlid": 1,
            "missing_section": 1, "path_mismatch": 1, "self_fragment_unresolved": 1,
        })
        findings = {f["category"]: f for f in self.detail(checked)["findings"]}
        self.assertEqual(findings["path_mismatch"]["current_path"], "docs/rules/style.md")
        self.assertEqual(findings["self_fragment_unresolved"]["target"], "#存在しない")
        self.assertRegex(findings["link_without_dlid"]["suggested_title"], r"^[0-9a-f]{12} dl-d00001$")

        found = self.scope(
            "find-referrers", *args, "--dlids", "dl-d00001", "dl-s00002", "DLID-s00000000002",
            key="references",
        )
        self.assertEqual(found["summary"]["sites"], 6)
        self.assertEqual(found["summary"]["unreferenced_dlids"], 1)
        sites = {item["dlid"]: item["sites"] for item in self.detail(found)["referrers"]}
        self.assertEqual(sites["dl-s00002"], [])  # 定義だけがあり、利用箇所は無い。
        lines = self.read(REFERENCES).decode().splitlines()
        self.assertEqual(
            [(site["path"], site["section_id"], lines[site["line"] - 1]) for site in sites["dl-d00001"]],
            [(REFERENCES, "dl-s00071", text) for text in (
                "[完全形式][style]", "[style][]", "[style]",
                "[style] と [別名][style] は同じ行にある。",
                # リンク先のパスが古くても、title の DLID から利用箇所を見つける。
                "[リンク先なし][gone]、[節なし][nosection]、[古いパス][moved]、[DLID なし][plain]。",
            )],
        )
        glossary_site, = sites["DLID-s00000000002"]
        self.assertEqual(lines[glossary_site["line"] - 1], "[旧形式の節][glossary]")
        self.assertEqual(snapshot(self.root), before)

    def test_embed_index_resolve_and_later_reference_impact_across_scopes(self):
        before = snapshot(self.root)
        issued = self.cli("issue-dlid", *SPECS, "--count", "12")["dlids"]
        self.assertEqual(len(set(issued)), 12)
        for value in issued:
            self.assertRegex(value.encode(), rb"\A" + SHORT + rb"\Z")
            self.assertNotIn(value.encode(), before[DESIGN])
        self.assertEqual(snapshot(self.root), before)
        self.assertFalse((self.root / ".doc-link").exists())

        checked = self.scope("check-dlid", *SPECS, key="specs")
        self.assertEqual(checked["counts"]["missing_document_id"], 1)
        self.assertEqual(
            {(p["path"], p["reason"]) for p in checked["problems"]},
            {("docs/specs/**/adr", "no_match"), ("docs/specs/**/plan", "excluded")},
        )
        self.scope("index-dlid", *RULES, key="rules")
        embedded = self.scope("embed-dlid", *SPECS, key="specs")
        self.assertEqual(embedded["written_counts"], {
            "document_ids": 1, "section_ids": 2, "replaced": 0,
        })
        target = self.read(REQUIREMENTS)
        document_id, = re.findall(rb"^doc_link_id: (" + SHORT + rb")$", target, re.M)
        section_id, = re.findall("^## 対象範囲".encode() + rb"<!-- (" + SHORT + rb") -->$", target, re.M)
        doc_id, section_id = document_id.decode(), section_id.decode()
        self.assertEqual(self.read(PLAN), before[PLAN])
        self.assertEqual(self.read(DESIGN), before[DESIGN])
        self.assertEqual(self.read(LATER), before[LATER])
        self.assertTrue(self.scope("check-dlid", *SPECS, key="specs")["clean"])
        self.assertEqual(self.scope("check-dlid-index", *SPECS, key="specs")["status"], "not_built")
        self.scope("index-dlid", *SPECS, key="specs")
        doc, section, legacy, unknown = self.cli(
            "resolve-dlid", *SPECS, *RULES, doc_id, section_id, "DLID-s00000000002", "DLID-zzzzzzzzzzzz",
        )["results"]
        self.assertEqual((doc["status"], doc["kind"], doc["path"]), ("resolved", "document", REQUIREMENTS))
        self.assertEqual((section["status"], section["kind"], section["anchor"]), ("resolved", "section", "対象範囲"))
        self.assertEqual((legacy["status"], legacy["path"]), ("resolved", "docs/rules/glossary.md"))
        self.assertEqual(unknown["status"], "no_record")
        old_hash = section["content_hash"]
        self.assertRegex(old_hash, r"^[0-9a-f]{12}$")

        source = self.root / LATER
        source.write_bytes(before[LATER] + (
            f'\n[対象範囲][scope]\n\n[scope]: ../specs/core/requirements/core.md#{section["anchor"]}'
            f' "{old_hash} {section_id}"\n'
        ).encode())
        reader = ("--key", "later", "--paths", LATER)
        self.scope("index-dlid", *reader, key="later")
        links = self.scope("check-links", "--key", "later", key="later")
        self.assertEqual(links["summary"]["matched_references"], 1)
        self.assertEqual(links["summary"]["findings_by_category"], {"link_without_dlid": 1})
        linked = snapshot(self.root)
        self.assertEqual(self.scope("embed-dlid", "--key", "later", key="later")["written_counts"], NO_WRITES)
        self.assertEqual(snapshot(self.root), linked)
        self.assertEqual(self.read(REQUIREMENTS), target)
        self.assertEqual(self.scope("check-impact", key="all")["counts"]["referrers"], 0)

        moved = "docs/specs/core/design/core-moved.md"
        (self.root / DESIGN).rename(self.root / moved)
        (self.root / REQUIREMENTS).write_bytes(target + "\n制約を追記する。\n".encode())
        stale = self.scope("check-dlid-index", key="all")
        self.assertEqual(stale["status"], "update_needed")
        changes = {d["doc_link_id"]: d for d in self.detail(stale)["documents"]}
        self.assertEqual(changes["dl-d00004"]["kinds"], ["path_changed"])
        self.assertEqual(changes["dl-d00004"]["new_path"], moved)
        self.assertEqual(changes[doc_id]["kinds"], ["content_changed"])
        stale_impact = self.scope("check-impact", key="all")
        self.assertEqual(stale_impact["status"], "update_needed")
        self.assertNotIn("changed_documents", self.detail(stale_impact))
        self.scope("index-dlid", "--key", "specs", key="specs")
        current, current_design = self.cli("resolve-dlid", *SPECS, section_id, "dl-d00004")["results"]
        self.assertEqual((current_design["status"], current_design["path"]), ("resolved", moved))
        self.assertNotEqual(current["content_hash"], old_hash)
        managed = snapshot(self.root)
        for _ in range(2):
            impact = self.scope("check-impact", key="all")
            self.assertEqual(impact["status"], "up_to_date")
            change, = self.detail(impact)["changed_documents"]
            referrer, = change["referrers"]
            self.assertEqual(change["path"], REQUIREMENTS)
            self.assertEqual(referrer["source_path"], LATER)
            self.assertEqual(referrer["target_section_id"], section_id)
            self.assertEqual(
                (referrer["recorded_hash"], referrer["current_hash"]),
                (old_hash, current["content_hash"]),
            )
        self.assertEqual(snapshot(self.root), managed)
        self.assertFalse((self.root / ".doc-link/tocs").exists())
        source.write_bytes(source.read_bytes().replace(old_hash.encode(), current["content_hash"].encode(), 1))
        self.assertEqual(self.scope("check-impact", key="all")["counts"]["referrers"], 0)


if __name__ == "__main__":
    unittest.main()
