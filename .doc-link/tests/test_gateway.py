"""公開 CLI から一時 worktree と MCP 境界までを検証する。"""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from fake_mcp import FakeMcp


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".doc-link" / "scripts"
SPEC = "docs/specs/example/requirements/requirements.md"
ADR = "docs/specs/example/adr/decision.md"
RULE = "docs/rule.md"
EXCLUDED = ("docs/reference/reference.md", "docs/specs/example/plan/plan.md")
ADDED = "docs/specs/example/requirements/addition.md"
MOVED = "docs/specs/example/requirements/moved.md"
LAYOUT = """\
# doc_structure_version: 3.0
rules:
  root_dirs:
    - docs/
  doc_types_map:
    docs/: rule
  patterns:
    target_glob: "**/*.md"
    exclude:
      - docs/specs
      - docs/reference
specs:
  root_dirs:
    - "docs/specs/**/requirements/"
    - "docs/specs/**/adr/"
    - "docs/specs/**/plan/"
  doc_types_map:
    "docs/specs/**/requirements/": requirement
    "docs/specs/**/adr/": adr
    "docs/specs/**/plan/": plan
  patterns:
    target_glob: "**/*.md"
    exclude:
      - plan
"""


def dlid(number):
    return f"DLID-{number:012d}"


LINK = f'[decision]: ../adr/decision.md "{dlid(3)}"'


def markdown(title, number, body="検索可能なサンプル文書です。"):
    return f"---\ndoc_link_id: {dlid(number)}\n---\n\n# {title} {dlid(number + 1)}\n\n{body}\n"


class GatewayTest(unittest.TestCase):
    def setUp(self):
        area = ROOT / ".doc-link" / "local" / "tests"
        area.mkdir(parents=True, exist_ok=True)
        work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="gateway-", dir=area)))
        self.root = work / "repo"
        self.root.mkdir()
        self.env = {
            key: value for key, value in os.environ.items()
            if not key.startswith(("GIT_", "OPENAI_", "DOC_DB_", "PROJECT_DOC_DB_"))
            and key not in {"PYTHONPATH", "PYTHONHOME", "CLAUDE_PROJECT_DIR"}
        }
        self.env.update(
            HOME=str(work / "home"),
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
            PYTHONDONTWRITEBYTECODE="1",
            no_proxy="127.0.0.1,localhost",
        )
        self.git("init", "--initial-branch=sample", "--template=")
        self.write(".doc_structure.yaml", LAYOUT)
        self.write(SPEC, markdown("Requirements", 1, f"See [decision].\n\n{LINK}"))
        self.write(ADR, markdown("Decision", 3))
        self.write(RULE, markdown("Rule", 5))
        for path in EXCLUDED:
            self.write(path, "# 対象外の文書\n")

    def write(self, name, content, root=None):
        path = (root or self.root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    @staticmethod
    def read_json(path):
        return json.loads(Path(path).read_text(encoding="utf-8"))

    def git(self, *args):
        result = subprocess.run(
            ["git", "-c", "user.name=Example", "-c", "user.email=example@example.invalid",
             "-c", "commit.gpgsign=false", *args],
            cwd=self.root, env=self.env, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def run_json(self, argv, *, status=0, cwd=None, env=None, stdin=None):
        result = subprocess.run(
            [sys.executable, *map(str, argv)], cwd=cwd or self.root, env=env or self.env,
            input=stdin, encoding="utf-8", capture_output=True, timeout=20,
        )
        diagnostics = f"{result.args!r}\nstdout: {result.stdout}\nstderr: {result.stderr}"
        try:
            payload = json.loads(result.stdout)
        except ValueError:
            self.fail(f"JSON 応答を取得できません: {diagnostics}")
        if result.returncode != status:
            scopes = payload.get("scopes", {})
            nested_errors = "\n".join(error for scope in scopes.values() for error in scope.get("errors", []))
            self.fail(f"終了コード {result.returncode} != {status}\n{nested_errors}\n{diagnostics}")
        return payload

    def cli(self, *args, root=None, **kwargs):
        return self.run_json(
            [SCRIPTS / "docs.py", "--project-root", root or self.root, *args], **kwargs,
        )

    def query(self, *args, **kwargs):
        return self.cli("query", "--task", "仕様と判断を検索", *args, **kwargs)

    def connect(self, fake):
        return self.write(".doc-db/doc-db.yaml", f"server:\n  port: {fake.port}\n", Path(self.env["HOME"]))

    def assert_action(self, response, scope, action):
        result = response["scopes"][scope]
        self.assertEqual(result.get("action"), action, response)
        return result

    def snapshot(self):
        return {".doc_structure.yaml": (self.root / ".doc_structure.yaml").read_bytes()} | {
            str(path.relative_to(self.root)): path.read_bytes()
            for directory in ("docs", ".doc-link")
            for path in (self.root / directory).rglob("*")
            if path.is_file() and not path.is_relative_to(self.root / ".doc-link/local")
        }

    def toc(self, scope):
        return self.read_json(self.root / ".doc-link" / "tocs" / f"{scope}.json")

    def deliver(self, build, documents=None):
        if documents is None:
            documents = [doc for batch in build["batches"] for doc in batch["documents"]]
        for doc in documents:
            self.cli(
                "worker-build", "deliver", "--build-id", build["build_id"],
                "--doc-id", doc["doc_link_id"], "--exit-value", "0",
                "--purpose", "資料の目的", "--applicable-tasks", "仕様を探す",
                "--summary", "概要", "--summary", "背景", "--summary", "目的",
                "--summary", "対象", "--summary", "結論",
                "--keywords", "仕様", "--keywords", "資料", "--keywords", "設計",
                "--keywords", "実装", "--keywords", "判断",
            )

    def test_blank_query_never_contacts_backend(self):
        with FakeMcp() as fake:
            self.connect(fake)
            for task in ("", " \t\u3000\n"):
                result = self.cli("query", "--scope", "specs", "--task", task, status=1)
                self.assertEqual(result["scopes"]["specs"]["errors"], ["検索のタスクが空である"])
            self.assertEqual(fake.requests, [])

    def test_issue_dlid_does_not_write_and_uses_configured_format(self):
        self.write(".doc-link/tocs/specs.json", "壊れた索引")
        for kind, prefix in (("short", "dl-"), ("long", "DLID-")):
            self.write(".doc-link/config.json", json.dumps({"dlid_format": kind}))
            before = self.snapshot()
            result = self.cli("issue-dlid", "--count", "3")
            self.assertEqual(result["dlid_format"], kind)
            self.assertEqual(len(set(result["dlids"])), 3)
            self.assertTrue(all(value.startswith(prefix) for value in result["dlids"]))
            self.assertEqual(self.snapshot(), before)
            self.assertFalse((self.root / ".doc-link/local").exists())

    def test_find_referrers_reports_uses_not_definitions_or_inline_links(self):
        self.write(SPEC, markdown(
            "Requirements", 1,
            f'See [decision] and [decision][].\n'
            f'See [inline](../adr/decision.md "{dlid(3)}").\n'
            f'`[decision]` ![image][decision]\n\n{LINK}\n{LINK}',
        ))
        self.write(".doc-link/tocs/specs.json", "壊れた索引")
        before = self.snapshot()
        result = self.cli("find-referrers", "--key", "changed", "--paths", SPEC,
                          "--dlids", dlid(3), dlid(3), "dl-000000")
        result = result["scopes"]["changed"]
        self.assertEqual(result["summary"]["sites"], 1)
        self.assertEqual(result["summary"]["unreferenced_dlids"], 1)
        detail = self.read_json(result["detail_path"])
        site, = detail["referrers"][0]["sites"]
        self.assertEqual(site["path"], SPEC)
        self.assertIn("See [decision]", (self.root / SPEC).read_text().splitlines()[site["line"] - 1])
        self.assertEqual(detail["referrers"][1]["sites"], [])
        self.assertEqual(self.snapshot(), before)

    def test_check_links_suggests_current_anchor_without_rewriting(self):
        self.write(SPEC, markdown(
            "Requirements", 1, "[old](#requirements)\n\n[bad](#missing)",
        ))
        self.write(RULE, markdown(
            "Rule", 5, f"[old](/unused)\n\n[section]({Path(SPEC).relative_to('docs').as_posix()}#requirements)",
        ))
        before = self.snapshot()
        result = self.cli("check-links", "--key", "changed", "--paths", SPEC, RULE)
        detail = self.read_json(result["scopes"]["changed"]["detail_path"])
        findings = detail["findings"]
        self.assertEqual(
            sum(f["category"] == "self_fragment_unresolved" for f in findings), 2,
        )
        self.assertEqual(
            [f["current_anchor"] for f in findings if "current_anchor" in f],
            [f"requirements-{dlid(2).lower()}"] * 2,
        )
        self.assertEqual(self.snapshot(), before)

    def test_local_runtime_is_not_scanned_or_indexed(self):
        private = self.write(".doc-link/local/work/private.md", "# ローカルデータ\n")
        (self.root / "private.md").symlink_to(private)
        result = self.run_json(
            ["-m", "doc_link.cli.check_dlid", "--all", "--project-root", self.root],
            cwd=SCRIPTS,
        )
        self.assertEqual(result["counts"]["missing_document_id"], len(EXCLUDED))
        with FakeMcp() as fake:
            self.connect(fake)
            self.cli("db", "generic", "add", str(self.root))
            documents = fake.requests_for("sync_documents")[-1]["documents"]
            self.assertFalse(any(Path(doc["path"]).name == private.name for doc in documents))
        self.assertFalse((self.root / ".temp").exists())

    def test_interrupted_toc_build_keeps_published_version_until_resumed(self):
        self.cli("backend", "--backend", "toc")
        initial = self.assert_action(self.cli("build", "--scope", "specs"), "specs",
                                     "invoke_toc_updater")
        self.deliver(initial)
        self.cli("build", "--scope", "specs", "--build-id", initial["build_id"])
        toc_path = self.root / ".doc-link/tocs/specs.json"
        published = toc_path.read_bytes()
        self.write(SPEC, markdown("改訂仕様", 1))
        self.write(ADR, markdown("改訂判断", 3))

        pending = self.assert_action(self.cli("build", "--scope", "specs"), "specs",
                                     "invoke_toc_updater")
        docs = [doc for batch in pending["batches"] for doc in batch["documents"]]
        self.assertEqual(len(docs), 2)
        self.deliver(pending, docs[:1])
        self.assertEqual(toc_path.read_bytes(), published)
        self.cli("build", "--scope", "rules", status=1)
        self.deliver(pending, docs[1:])
        done = self.assert_action(
            self.cli("build", "--scope", "specs", "--build-id", pending["build_id"]),
            "specs", "done",
        )
        self.assertEqual(done["version"], json.loads(published)["version"] + 1)

    def test_prepare_formats_only_its_scope_and_continues_after_toc_resume(self):
        # HOME は隔離したまま、mise に準備済みの dprint を使わせる。
        dprint = subprocess.run(
            ["mise", "where", "dprint"], cwd=ROOT, capture_output=True,
            text=True, check=True, timeout=15,
        )
        self.env["MISE_DATA_DIR"] = str(Path(dprint.stdout.strip()).parents[2])
        self.env["MISE_AUTO_INSTALL"] = "0"
        self.env["DPRINT_CACHE_DIR"] = str(ROOT / ".doc-link/local/tests/dprint-cache")
        shutil.copyfile(ROOT / "dprint.jsonc", self.root / "dprint.jsonc")
        self.cli("backend", "--backend", "toc")
        raw_spec = "# 追加の仕様\n\n*   項目\n"
        raw_rule = "# 開発ルール\n\n*   項目\n"
        source = self.write(ADDED, raw_spec)
        rule = self.write(RULE, raw_rule)
        inbound = self.write("README.md", f"*   [参照]({ADDED}#追加の仕様)\n")
        excluded = self.write(EXCLUDED[0], "# 対象外の文書\n\n*   項目\n")
        original_excluded = excluded.read_bytes()

        initial = self.cli("build", "--prepare-documents")
        pending = initial["pending_scopes"]
        self.assertEqual(pending, ["rules"])
        build = self.assert_action(initial, "specs", "invoke_toc_updater")
        text = source.read_text(encoding="utf-8")
        self.assertIn("\n- 項目\n", text)
        self.assertRegex(text, r"(?m)^# 追加の仕様 <!-- dl-[0-9a-hjkmnp-tv-z]{6} -->$")
        self.assertEqual(inbound.read_text(encoding="utf-8"),
                         f"*   [参照]({ADDED}#追加の仕様)\n")
        self.assertEqual(rule.read_text(encoding="utf-8"), raw_rule)
        self.assertEqual(excluded.read_bytes(), original_excluded)
        prepared_spec = source.read_bytes()
        prepared_link = inbound.read_bytes()

        self.deliver(build)
        self.assert_action(self.cli("build", "--scope", "specs", "--build-id", build["build_id"]),
                           "specs", "done")
        self.assertEqual(rule.read_text(encoding="utf-8"), raw_rule)
        for scope in pending:
            rules = self.assert_action(self.cli("build", "--scope", scope, "--prepare-documents"),
                                       scope, "invoke_toc_updater")
            text = rule.read_text(encoding="utf-8")
            self.assertRegex(text, r"doc_link_id: dl-[0-9a-hjkmnp-tv-z]{6}\n")
            self.assertIn("\n- 項目\n", text)
            self.deliver(rules)
            self.assert_action(self.cli("build", "--scope", scope, "--build-id", rules["build_id"]),
                               scope, "done")
        self.assertEqual(source.read_bytes(), prepared_spec)
        self.assertEqual(inbound.read_bytes(), prepared_link)
        self.assertEqual(excluded.read_bytes(), original_excluded)
        for scope, result in self.cli("check-toc")["scopes"].items():
            self.assertEqual(result["status"], "up_to_date", scope)

    def test_check_toc_rejects_targets_without_a_key_without_writing(self):
        before = self.snapshot()
        result = self.cli("check-toc", "--paths", SPEC, status=1)
        self.assertTrue(result["errors"])
        self.assertIn("--key", result["errors"][0])
        self.assertEqual(self.snapshot(), before)

    def test_check_toc_rejects_unreadable_source_and_corrupt_index_without_writing(self):
        self.cli("backend", "--backend", "toc")
        build = self.assert_action(self.cli("build", "--scope", "specs"), "specs",
                                   "invoke_toc_updater")
        self.deliver(build)
        self.cli("build", "--scope", "specs", "--build-id", build["build_id"])
        source = self.root / SPEC
        original = source.read_bytes()
        source.write_bytes(b"\xff")
        before = self.snapshot()
        error = self.cli("check-toc", "--scope", "specs", status=1)["scopes"]["specs"]
        self.assertNotIn("status", error)
        self.assertTrue(any(SPEC in message for message in error["errors"]), error)
        self.assertEqual(self.snapshot(), before)

        source.write_bytes(original)
        toc_path = ".doc-link/tocs/specs.json"
        self.write(toc_path, "{")
        before = self.snapshot()
        error = self.cli("check-toc", "--scope", "specs", status=1)["scopes"]["specs"]
        self.assertNotIn("status", error)
        self.assertTrue(any(toc_path in message for message in error["errors"]), error)
        self.assertEqual(self.snapshot(), before)

    def test_reissue_updates_inbound_links_even_when_the_old_anchor_still_exists(self):
        old_anchor = f"example-{dlid(2).lower()}"
        source = self.write(
            ADDED, f"# Example {dlid(2)}\n\n[Same](#{old_anchor})\n\n## Example\n",
        )
        inbound = self.write(
            "README.md",
            f"[Inline]({ADDED}?view=1#{old_anchor})\n\n[Reference][target]\n\n"
            f'[target]: <{ADDED}#example> "title"\n\n'
            f"`[Code]({ADDED}#{old_anchor})`\n\n[External](https://example.invalid/#example)\n",
        )
        self.cli(
            "embed-dlid", "--key", "changed", "--paths", ADDED, SPEC,
            "--origin", dlid(2), SPEC, "section", "5",
        )
        text = source.read_text(encoding="utf-8")
        self.assertIn("[Same](#example)", text)
        updated = inbound.read_text(encoding="utf-8")
        self.assertIn(f"[Inline]({ADDED}?view=1#example)", updated)
        self.assertIn(f'[target]: <{ADDED}#example-1> "title"', updated)
        self.assertIn(f"`[Code]({ADDED}#{old_anchor})`", updated)
        self.assertIn("[External](https://example.invalid/#example)", updated)
        self.cli("embed-dlid", "--key", "changed", "--paths", ADDED)
        self.assertEqual(inbound.read_text(encoding="utf-8"), updated)

    def test_unrewritable_anchor_stops_embedding_before_writing(self):
        source = self.write(ADDED, f"# Example {dlid(2)}\n")
        inbound = self.write(
            "README.md", f"[Link]({ADDED}#ex&#97;mple-{dlid(2).lower()})\n",
        )
        originals = (source.read_bytes(), inbound.read_bytes())
        result = self.cli(
            "embed-dlid", "--key", "changed", "--paths", ADDED, SPEC,
            "--origin", dlid(2), SPEC, "section", "5", status=4,
        )
        self.assertIn("安全に更新できない", result["scopes"]["changed"]["errors"][0])
        self.assertEqual((source.read_bytes(), inbound.read_bytes()), originals)

    def test_explicit_anchor_collision_blocks_legacy_reissue(self):
        source = self.write(ADDED, f'<a id="example"></a>\n\n# Example {dlid(2)}\n')
        inbound = self.write("README.md", f"[Link]({ADDED}#example-{dlid(2).lower()})\n")
        originals = source.read_bytes(), inbound.read_bytes()
        result = self.cli(
            "embed-dlid", "--key", "changed", "--paths", ADDED, SPEC,
            "--origin", dlid(2), SPEC, "section", "5", status=4,
        )
        self.assertIn("明示アンカーと競合", result["scopes"]["changed"]["errors"][0])
        self.assertEqual((source.read_bytes(), inbound.read_bytes()), originals)

    def test_build_only_excludes_unmanaged_documents_and_explicit_prepare_adds_ids(self):
        source = self.write(ADDED, "# 追加の仕様\n\nDLID のない文書です。\n")
        original = source.read_bytes()
        with FakeMcp() as fake:
            self.connect(fake)
            built = self.assert_action(self.cli("build", "--scope", "specs"), "specs", "done")
            self.assertEqual(built["excluded_counts"]["missing"], 1)
            self.assertEqual(source.read_bytes(), original)
            prepared = self.assert_action(
                self.cli("build", "--scope", "specs", "--prepare-documents"), "specs", "done",
            )
            self.assertEqual(prepared["excluded_counts"]["missing"], 0)
            self.assertEqual(prepared["dlid"]["written_counts"]["document_ids"], 1)
            self.assertRegex(source.read_text(encoding="utf-8"), r"doc_link_id: dl-[0-9a-hjkmnp-tv-z]{6}\n")

    def test_config_uses_long_ids_and_survives_backend_change(self):
        source = self.write(ADDED, "# 追加の仕様\n")
        self.assertEqual(self.cli("backend")["dlid_format"], "short")
        self.assertTrue(self.cli("backend", "--dlid-format", "long")["changed"])
        config = self.root / ".doc-link/config.json"
        self.assertEqual(self.read_json(config), {"dlid_format": "long"})
        self.cli("backend", "--backend", "toc")
        self.assertEqual(self.read_json(config), {"backend": "toc", "dlid_format": "long"})
        self.cli("embed-dlid", "--scope", "specs")
        self.assertRegex(source.read_text(encoding="utf-8"), r"doc_link_id: DLID-[0-9a-hjkmnp-tv-z]{12}\n")
        pending = self.write("docs/specs/example/requirements/pending.md", "# 追加の仕様\n")
        result = self.assert_action(
            self.cli("build", "--scope", "specs", "--prepare-documents"),
            "specs", "invoke_toc_updater",
        )
        self.assertRegex(pending.read_text(encoding="utf-8"), r"doc_link_id: DLID-[0-9a-hjkmnp-tv-z]{12}\n")
        self.cli("abandon-build", "--build-id", result["build_id"])
        previous = config.read_bytes()
        self.assertFalse(self.cli("backend", "--dlid-format", "long")["changed"])
        self.assertEqual(config.read_bytes(), previous)
        changed = self.cli("backend", "--dlid-format", "short")
        self.assertEqual(changed["previous_dlid_format"], "long")
        self.assertEqual(self.read_json(config), {"backend": "toc", "dlid_format": "short"})

    def test_unreadable_markdown_only_warns_when_outside_the_embed_target(self):
        source = self.write(ADDED, "# 追加の仕様\n")
        bad = self.write("docs/bad.md", "")
        bad.write_bytes(b"\xff")
        before = source.read_bytes()
        self.cli("embed-dlid", "--all", status=1)
        self.assertEqual(source.read_bytes(), before)
        result = self.cli("embed-dlid", "--scope", "specs")["scopes"]["specs"]
        self.assertTrue(any(warning.startswith("docs/bad.md:") for warning in result["warnings"]))
        self.assertNotEqual(source.read_bytes(), before)
        self.assertEqual(bad.read_bytes(), b"\xff")

    def test_invalid_dlid_config_rejects_writes_before_document_preparation(self):
        source = self.write(ADDED, "# 追加の仕様\n")
        original = source.read_bytes()
        self.write("dprint.json", '{"invalid deliberately": true}')
        self.write(".doc-link/config.json", '{"dlid_format":null}')
        result = self.cli("build", "--scope", "specs", "--prepare-documents", status=1)["scopes"]["specs"]
        self.assertEqual(result["stage"], "config")
        result = self.cli("embed-dlid", "--scope", "specs", status=1)["scopes"]["specs"]
        self.assertIn("dlid_format", result["errors"][0])
        self.assertEqual(source.read_bytes(), original)

    def test_rerank_failure_discards_results_without_retrying_or_switching(self):
        with FakeMcp() as fake:
            self.connect(fake)
            self.assert_action(self.cli("build", "--scope", "specs"), "specs", "done")
            key = fake.requests_for("sync_documents")[-1]["key"]
            fake.query_results[key] = [{"path": SPEC, "heading_path": f"Requirements {dlid(2)}"}]
            fake.query_warnings[key] = ["rerank failed, kept merged order: service detail"]
            response = self.query("--scope", "specs", status=1)["scopes"]["specs"]
            self.assertIn("リランクが失敗", response["errors"][0])
            self.assertNotIn("service detail", str(response))
            self.assertNotIn("documents", response)
            self.assertEqual(len(fake.requests_for("query")), 1)

            fake.query_warnings[key] = ["rerank fell back to local: HTTP 500"]
            successful = self.assert_action(self.query("--scope", "specs"), "specs", "docdb_result")
            self.assertEqual([item["doc_link_id"] for item in successful["documents"]], [dlid(1)])

            fake.query_warnings[key] = [None]
            invalid = self.query("--scope", "specs", status=1)["scopes"]["specs"]
            self.assertIn("warnings が文字列の配列でない", invalid["errors"][0])

    def test_short_ids_can_be_issued_indexed_checked_and_resolved_alongside_long_ids(self):
        source = self.write(ADDED, "# 追加の仕様\n")
        original_rule = (self.root / RULE).read_bytes()
        with FakeMcp() as fake:
            self.connect(fake)
            self.assert_action(
                self.cli("build", "--scope", "specs", "--prepare-documents"), "specs", "done",
            )
            text = source.read_text(encoding="utf-8")
            _, doc_id, _, _, heading = text.splitlines()
            doc_id = doc_id.split(": ", 1)[1]
            section_id = heading.removesuffix(" -->").rsplit("<!-- ", 1)[1]
            for value in (doc_id, section_id):
                self.assertRegex(value, r"^dl-[0-9a-hjkmnp-tv-z]{6}$")
            self.assertEqual((self.root / RULE).read_bytes(), original_rule)
            results = self.cli("resolve-dlid", dlid(1), doc_id, section_id)["results"]
            self.assertEqual([item["path"] for item in results], [SPEC, ADDED, ADDED])
            anchor = "追加の仕様"
            self.assertEqual(results[-1]["anchor"], anchor)
            sync = fake.requests_for("sync_documents")[-1]
            fake.query_results[sync["key"]] = [{"path": ADDED, "heading_path": heading[2:]}]
            query = self.assert_action(self.query("--scope", "specs"), "specs", "docdb_result")
            hit, = query["documents"]
            self.assertEqual(hit["doc_link_id"], doc_id)
            self.assertEqual(hit["sections"], [{"heading": "追加の仕様", "section_id": section_id}])
            self.write(SPEC, markdown(
                "Requirements", 1, f'See [target].\n\n[target]: addition.md#{anchor} "{section_id}"',
            ))
            links = self.cli("check-links", "--scope", "specs")["scopes"]["specs"]
            self.assertEqual(links["summary"]["matched_references"], 1)
            ids = self.cli("check-dlid", "--scope", "specs")["scopes"]["specs"]
            self.assertTrue(ids["clean"], ids)
            before = source.read_bytes()
            self.cli("embed-dlid", "--scope", "specs")
            self.assertEqual(source.read_bytes(), before)

    def test_resolve_document_uses_confirmed_hash_not_summary_hash(self):
        self.cli("backend", "--backend", "toc")
        build = self.assert_action(self.cli("build", "--scope", "specs"), "specs",
                                   "invoke_toc_updater")
        self.deliver(build)
        self.cli("build", "--scope", "specs", "--build-id", build["build_id"])
        doc_id = dlid(1)
        info_path = f".doc-link/documents/{doc_id}.json"
        info = self.read_json(self.root / info_path)
        confirmed = info["applied_hash"]
        info["content_hash"] = "0" * 64
        self.assertNotEqual(info["content_hash"][:12], confirmed[:12])
        self.write(info_path, json.dumps(info))
        self.write(SPEC, markdown("未反映の編集", 1))

        def assert_hash(expected, state):
            before = self.snapshot()
            result, = self.cli("resolve-dlid", doc_id)["results"]
            self.assertEqual(result["status"], "resolved")
            self.assertEqual(result["content_hash"], expected)
            self.assertEqual(result["content_hash_state"], state)
            self.assertEqual(self.snapshot(), before)

        assert_hash(confirmed[:12], "recorded")

        # 旧形式の ToC は文書の確定ハッシュを ToC 自体に保持する。
        toc = self.toc("specs")
        toc.update(
            documents=[{"doc_link_id": doc_id, "applied_hash": info["content_hash"]}],
            sections=[], references=[], last_checks=[],
        )
        self.write(".doc-link/tocs/specs.json", json.dumps(toc))
        assert_hash(confirmed[:12], "recorded")
        for field in ("applied_hash", "sections", "references", "last_check"):
            del info[field]
        self.write(info_path, json.dumps(info))
        toc["documents"][0]["applied_hash"] = confirmed
        self.write(".doc-link/tocs/specs.json", json.dumps(toc))
        assert_hash(confirmed[:12], "recorded")
        toc["toc_key"] = "other"
        self.write(".doc-link/tocs/other.json", json.dumps(toc))
        assert_hash(confirmed[:12], "recorded")
        toc["documents"][0]["applied_hash"] = info["content_hash"]
        self.write(".doc-link/tocs/other.json", json.dumps(toc))
        assert_hash(None, "unavailable")
        (self.root / ".doc-link/tocs/specs.json").unlink()
        (self.root / ".doc-link/tocs/other.json").unlink()
        assert_hash(None, "unavailable")

    def test_public_explicit_targets_for_checks_build_and_search(self):
        with FakeMcp() as fake:
            self.connect(fake)
            only = self.cli("check-links", "--key", "changed", "--paths", SPEC)
            self.assertEqual(only["scopes"]["changed"]["summary"]["matched_references"], 1)
            self.assertIn("all", self.cli("check-dlid", "--all")["scopes"])
            args = ("--key", "independent", "--dirs", "docs/specs", "--exclude", "adr")
            self.assert_action(self.cli("build", *args), "independent", "done")
            self.assertEqual(list(self.toc("independent")["documents"]), [dlid(1)])
            self.cli("build", "--key", "specs", "--paths", SPEC, status=1)
            self.assertFalse((self.root / ".doc-link/tocs/specs.json").exists())
            (self.root / SPEC).rename(self.root / MOVED)
            stale = self.assert_action(self.query(*args), "independent", "rebuild_required")
            target = stale["target_file"]
            self.assert_action(self.cli("build", "--target-file", target), "target-file", "done")
            self.assert_action(self.query("--target-file", target), "target-file", "docdb_result")

    def test_empty_docdb_index_syncs_without_querying_missing_key(self):
        with FakeMcp() as fake:
            self.connect(fake)
            self.assert_action(self.cli("build", "--scope", "specs"), "specs", "done")
            (self.root / SPEC).unlink()
            (self.root / ADR).unlink()
            self.assert_action(self.cli("build", "--scope", "specs"), "specs", "done")
            payload = self.query("--scope", "specs")
            result = self.assert_action(payload, "specs", "docdb_result")
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(result["documents"], [])
            self.assertEqual(result["unmapped"], 0)
            self.assertEqual([request["documents"] for request in fake.requests_for("sync_documents")][-2:],
                             [[], []])
            self.assertEqual(fake.requests_for("query"), [])

    def test_abandoned_toc_build_can_be_restarted(self):
        self.cli("backend", "--backend", "toc")
        initial = self.assert_action(self.cli("build", "--scope", "specs"), "specs",
                                     "invoke_toc_updater")
        self.deliver(initial)
        original = self.assert_action(
            self.cli("build", "--scope", "specs", "--build-id", initial["build_id"]),
            "specs", "done",
        )
        self.write(ADR, markdown("改訂判断", 3))
        pending = self.assert_action(self.cli("build", "--scope", "specs"), "specs",
                                     "invoke_toc_updater")
        build_id = pending["build_id"]
        before = self.snapshot()
        self.cli("abandon-build", "--build-id", build_id + "-other", status=1)
        self.cli("build", "--scope", "rules", status=1)
        self.assertEqual(self.cli("abandon-build", "--build-id", build_id)["status"], "ok")
        self.assertEqual(self.snapshot(), before)
        self.cli("build", "--scope", "specs", "--build-id", build_id, status=1)
        retry = self.assert_action(self.cli("build", "--scope", "specs"), "specs",
                                   "invoke_toc_updater")
        self.assertNotEqual(retry["build_id"], build_id)
        self.deliver(retry)
        done = self.assert_action(
            self.cli("build", "--scope", "specs", "--build-id", retry["build_id"]),
            "specs", "done",
        )
        self.assertEqual(done["version"], original["version"] + 1)

    def test_duplicate_dlids_require_origin_and_keep_the_original(self):
        duplicate = self.write(ADDED, markdown("Copy", 1))
        before = self.snapshot()
        refused = self.cli("embed-dlid", "--scope", "specs", status=3)["scopes"]["specs"]
        self.assertTrue(refused["duplicates"])
        self.assertEqual(self.snapshot(), before)
        self.cli("embed-dlid", "--scope", "specs",
                 "--origin", dlid(1), SPEC, "document", "-",
                 "--origin", dlid(2), SPEC, "section", "5")
        self.assertEqual((self.root / SPEC).read_bytes(), before[SPEC])
        self.assertNotIn(dlid(1), duplicate.read_text(encoding="utf-8"))
        self.assertNotIn(dlid(2), duplicate.read_text(encoding="utf-8"))
        counts = self.cli("check-dlid", "--scope", "specs")["scopes"]["specs"]["counts"]
        self.assertTrue(all(count == 0 for count in counts.values()), counts)

    def test_section_link_reports_moved_path_and_renamed_anchor(self):
        def link(path, anchor):
            return markdown("Requirements", 1, f'See [decision].\n\n[decision]: {path}#{anchor} "{dlid(4)}"')

        def check():
            return self.cli("check-links", "--scope", "specs")["scopes"]["specs"]

        self.write(SPEC, link("../adr/decision.md", f"decision-{dlid(4).lower()}"))
        self.assertEqual(check()["summary"]["matched_references"], 1)
        moved = "docs/specs/example/adr/moved.md"
        (self.root / ADR).rename(self.root / moved)
        finding, = self.read_json(check()["detail_path"])["findings"]
        self.assertEqual((finding["category"], finding["current_path"]), ("path_mismatch", moved))

        self.write(moved, markdown("Revised", 3))
        self.write(SPEC, link("../adr/moved.md", f"decision-{dlid(4).lower()}"))
        finding, = self.read_json(check()["detail_path"])["findings"]
        self.assertEqual(finding["category"], "fragment_mismatch")
        self.assertEqual(finding["current_anchor"], f"revised-{dlid(4).lower()}")
        self.write(SPEC, link("../adr/moved.md", finding["current_anchor"]))
        self.assertEqual(check()["summary"]["matched_references"], 1)

    def test_impact_reports_referrer_until_recorded_hash_is_updated(self):
        def write_reference(digest):
            self.write(SPEC, markdown("Requirements", 1,
                       f'See [decision].\n\n[decision]: ../adr/decision.md "{digest[:12]} {dlid(3)}"'))

        def impact():
            return self.cli("check-impact", "--scope", "specs")["scopes"]["specs"]

        with FakeMcp() as fake:
            self.connect(fake)
            old = hashlib.sha256((self.root / ADR).read_bytes()).hexdigest()
            write_reference(old)
            self.cli("build", "--scope", "specs")
            self.assertEqual(impact()["counts"]["referrers"], 0)
            revised = self.write(ADR, markdown("Decision", 3, "判断を変更しました。"))
            current = hashlib.sha256(revised.read_bytes()).hexdigest()
            self.assertEqual(impact()["status"], "rebuild_needed")
            self.cli("build", "--scope", "specs")
            result = impact()
            self.assertEqual(result["counts"]["referrers"], 1)
            changed, = self.read_json(result["detail_path"])["changed_documents"]
            referrer, = changed["referrers"]
            self.assertEqual(referrer["source_path"], SPEC)
            self.assertEqual((referrer["recorded_hash"], referrer["current_hash"]),
                             (old[:12], current[:12]))
            write_reference(current)
            self.assertEqual(impact()["counts"]["referrers"], 0)

    def test_docdb_build_scopes_and_query_sync_without_editing_documents(self):
        with FakeMcp() as fake:
            self.connect(fake)
            before = self.snapshot()
            directory = self.cli("resolve-dir", "--", "--dir-of", "adr", "--feature", "example")
            self.assertEqual(directory["dir"], str(Path(ADR).parent) + "/")
            unbuilt = self.query()
            self.assertEqual(unbuilt["status"], "pending")
            self.assertEqual(set(unbuilt["scopes"]), {"specs", "rules"})
            for scope in ("specs", "rules"):
                self.assert_action(unbuilt, scope, "initial_build_required")
            self.assertEqual(self.snapshot(), before)
            self.assertEqual(fake.requests, [])

            built = self.cli("build")
            self.assertEqual(built["status"], "ok", built)
            spec = self.assert_action(built, "specs", "done")
            rule = self.assert_action(built, "rules", "done")
            self.assertEqual(spec["docdb_sync"]["listed"], 2)
            self.assertEqual(rule["docdb_sync"]["listed"], 1)
            self.assertEqual(spec["reference_check"]["summary"], {"match": 1})
            spec_sync, rule_sync = fake.requests_for("sync_documents")
            self.assertNotEqual(spec_sync["key"], rule_sync["key"])
            self.assertEqual(spec_sync["series"], rule_sync["series"])
            self.assertEqual(spec_sync["documents"], [
                {"path": path, "local_path": str(self.root / path)} for path in sorted((SPEC, ADR))
            ])
            self.assertEqual([document["path"] for document in rule_sync["documents"]], [RULE])
            self.assertEqual(set(self.toc("specs")["documents"]), {dlid(1), dlid(3)})
            after_default = self.snapshot()
            self.assert_action(self.query("--scope", "adr"), "adr", "initial_build_required")
            adr = self.assert_action(self.cli("build", "--scope", "adr"), "adr", "done")
            self.assertEqual(adr["docdb_sync"]["listed"], 1)
            adr_sync = fake.requests_for("sync_documents")[-1]
            self.assertNotIn(adr_sync["key"], {spec_sync["key"], rule_sync["key"]})
            self.assertEqual(
                [document["path"] for document in adr_sync["documents"]], [ADR],
            )
            after_adr = self.snapshot()
            for path, value in after_default.items():
                self.assertEqual(after_adr[path], value, f"ADR 構築が {path} を変更した")
            self.assertEqual(set(self.toc("adr")["documents"]), {dlid(3)})

            fake.query_results[spec_sync["key"]] = [
                {"path": ADR, "heading_path": f"Decision {dlid(4)}"},
                {"path": ADR, "heading_path": f"Decision {dlid(4)}"},
                {"path": "docs/unknown.md"},
            ]
            found = self.query("--scope", "specs", "--scope", "rules")
            self.assertEqual(found["status"], "ok")
            spec = self.assert_action(found, "specs", "docdb_result")
            rule = self.assert_action(found, "rules", "docdb_result")
            self.assertEqual(spec["freshness"], "current")
            self.assertEqual(spec["unmapped"], 1)
            self.assertEqual(len(spec["documents"]), 1)
            hit = spec["documents"][0]
            self.assertEqual((hit["doc_link_id"], hit["recorded_path"], hit["relevance"], hit["rank"]),
                             (dlid(3), ADR, "maybe", 1))
            self.assertEqual(hit["sections"], [{"heading": "Decision", "section_id": dlid(4)}])
            self.assertEqual(rule["documents"], [])
            self.assertEqual(self.snapshot(), after_adr)
            self.assertEqual(len(fake.requests_for("sync_documents")), 5)
            self.assertEqual(
                [(args["key"], args["query"], args["mode"]) for args in fake.requests_for("query")],
                [
                    (spec_sync["key"], "仕様と判断を検索", "rerank"),
                    (rule_sync["key"], "仕様と判断を検索", "rerank"),
                ],
            )

    def test_stale_move_add_delete_and_rebuild_from_returned_target(self):
        with FakeMcp() as fake:
            self.connect(fake)
            initial = self.assert_action(self.cli("build", "--scope", "specs"), "specs", "done")
            links = self.cli("check-links", "--scope", "specs")["scopes"]["specs"]
            self.assertEqual(links["summary"]["matched_references"], 1)
            (self.root / SPEC).rename(self.root / MOVED)
            (self.root / ADR).unlink()
            self.write(ADDED, "# Addition\n\n新しい文書です。\n")
            before = self.snapshot()

            dlids = self.cli("check-dlid", "--scope", "specs")["scopes"]["specs"]
            self.assertEqual(dlids["counts"]["missing_document_id"], 1)
            self.assertEqual(dlids["counts"]["missing_section_id"], 1)
            for operation in ("check-toc", "check-impact"):
                check = self.cli(operation, "--scope", "specs")["scopes"]["specs"]
                self.assertEqual(check["status"], "rebuild_needed", check)
            stale = self.assert_action(self.query("--scope", "specs"), "specs", "rebuild_required")
            self.assertEqual(stale["reason"], "toc_stale")
            self.assertEqual({key: stale["scale"][key] for key in ("new", "departed", "path_changed")},
                             {"new": 0, "departed": 1, "path_changed": 1})
            self.assertEqual(self.snapshot(), before)
            self.assertEqual(len(fake.requests_for("sync_documents")), 1)
            self.assertEqual(fake.requests_for("query"), [])

            target = stale["target_file"]
            self.assertTrue(Path(target).is_relative_to(self.root / ".doc-link/local/work"))
            rebuilt = self.assert_action(
                self.cli("build", "--target-file", target, "--prepare-documents"), "target-file", "done",
            )
            self.assertGreater(rebuilt["version"], initial["version"])
            changes = rebuilt["change_summary"]["documents"]
            self.assertEqual({key: changes[key] for key in ("new", "departed", "path_changed")},
                             {"new": 1, "departed": 1, "path_changed": 1})
            self.assertEqual([doc["path"] for doc in fake.requests_for("sync_documents")[-1]["documents"]],
                             [ADDED, MOVED])
            resolved = self.cli("resolve-dlid", dlid(1), dlid(2))["results"]
            self.assertEqual([(item["status"], item["path"]) for item in resolved],
                             [("resolved", MOVED), ("resolved", MOVED)])
            links = self.cli("check-links", "--scope", "specs")["scopes"]["specs"]
            self.assertEqual(links["summary"]["findings"], 1)
            current = self.assert_action(
                self.query("--choice", "rebuild", "--target-file", target),
                "target-file", "docdb_result",
            )
            self.assertEqual(current["documents"], [])

    def test_failed_scope_can_resync_without_republishing_toc(self):
        with FakeMcp() as fake:
            self.connect(fake)
            initial = self.cli("build")
            rules_version = self.assert_action(initial, "rules", "done")["version"]
            spec_key = fake.requests_for("sync_documents")[0]["key"]
            self.write(SPEC, markdown("Revised", 1, f"See [decision].\n\n{LINK}"))
            fake.sync_errors[spec_key] = "INTERNAL_ERROR"
            partial = self.cli("build", status=4)
            self.assertEqual(partial["status"], "error")
            failed = partial["scopes"]["specs"]
            self.assertEqual(failed["exit_code"], 4)
            self.assertTrue(failed["toc_published"])
            self.assertEqual(failed["docdb_sync"]["status"], "failed")
            rule = self.assert_action(partial, "rules", "done")
            self.assertEqual(rule["version"], rules_version)
            self.assertFalse(rule["published"])

            current = self.query(status=1)
            self.assertTrue(current["scopes"]["specs"]["errors"])
            self.assert_action(current, "rules", "docdb_result")
            self.assertNotIn(spec_key, [args["key"] for args in fake.requests_for("query")])
            del fake.sync_errors[spec_key]
            retried = self.assert_action(self.cli("build", "--scope", "specs"), "specs", "done")
            self.assertFalse(retried["published"])
            self.assertEqual(retried["version"], failed["version"])
            self.assert_action(self.query("--scope", "specs"), "specs", "docdb_result")

            fake.query_errors[spec_key] = "EMBEDDING_FAILED"
            problem = self.assert_action(self.query("--scope", "specs"), "specs", "docdb_failed")
            self.assertNotIn("documents", problem)
            self.assertNotIn("fake failure", json.dumps(problem))
            fake.query_errors.clear()
            self.assert_action(self.query("--scope", "specs"), "specs", "docdb_result")

    def test_unavailable_mcp_waits_for_choice_and_recovers(self):
        git = shutil.which("git", path=self.env["PATH"])
        self.assertIsNotNone(git)
        bin_path = self.root / "bin"
        marker = self.root / "unexpected-start"
        binary = self.write("bin/doc-db", "#!/bin/sh\n: > unexpected-start\nexit 1\n")
        binary.chmod(0o755)
        (bin_path / "git").symlink_to(git)
        self.env["PATH"] = str(bin_path)
        with FakeMcp() as fake:
            self.connect(fake)
            self.assert_action(self.cli("build", "--scope", "specs"), "specs", "done")
            before = self.snapshot()
            fake.unavailable = True
            source = self.write(ADDED, "# DLID のない文書\n")
            original = source.read_bytes()
            self.assert_action(self.cli("build", "--scope", "specs"), "specs",
                               "confirm_docdb_startup")
            self.assertEqual(source.read_bytes(), original)
            source.unlink()
            probes = fake.probes
            stopped = self.assert_action(self.query("--scope", "specs"), "specs",
                                         "confirm_docdb_startup")
            self.assertEqual({option["id"] for option in stopped["options"]}, {"start", "toc"})
            self.assertEqual(fake.probes, probes + 1)
            switched = self.assert_action(
                self.query("--scope", "specs", "--docdb-startup", "toc"),
                "specs", "rebuild_required",
            )
            self.assertEqual(switched["backend"], "toc")
            self.assertEqual(switched["reason"], "ai_fields_needed")
            self.assertEqual(fake.probes, probes + 1)
            self.assertFalse(marker.exists())
            self.assertEqual(self.snapshot(), before)
            fake.unavailable = False
            self.assert_action(self.query("--scope", "specs"), "specs", "docdb_result")
            self.assertEqual(len(fake.requests_for("sync_documents")), 2)

    def test_toc_build_and_worker_collection(self):
        with FakeMcp() as fake:
            self.connect(fake)
            self.assertEqual(self.cli("backend", "--backend", "toc")["backend"], "toc")
            self.assertEqual(self.cli("backend")["backend"], "toc")
            start = self.cli("build")
            self.assertEqual(start["pending_scopes"], ["rules"])
            build = self.assert_action(start, "specs", "invoke_toc_updater")
            self.assertTrue(build["forced"])
            build_id = build["build_id"]
            blocked = self.cli("build", "--scope", "rules", status=1)
            self.assertIn(build_id, blocked["scopes"]["rules"]["errors"][0])
            self.deliver(build)
            done = self.assert_action(
                self.cli("build", "--scope", "specs", "--build-id", build_id), "specs", "done",
            )
            self.assertEqual(done["generated_count"], 2)
            before = self.snapshot()
            japanese_reason = "設計判断の根拠が「本文」にある。"
            for match in (True, False):
                search = self.assert_action(
                    self.query("--scope", "specs"), "specs", "invoke_query_worker",
                )
                for worker_id in search["workers"]:
                    while True:
                        item = self.cli("worker-query", "next", worker_id)
                        if item["done"]:
                            break
                        doc = self.read_json(item["item_path"])
                        answer = {"relevance": "no"}
                        if match and doc["title"] == "Decision":
                            answer = {"relevance": "yes", "reason": japanese_reason, "headings": ["Decision"]}
                        path = Path(item["answer_path"])
                        submit = ("worker-query", "answer-file", worker_id, str(item["position"]))
                        self.cli(*submit, status=1)
                        if answer["relevance"] == "yes":
                            invalid = {**answer, "headings": ["存在しない見出し"]}
                            path.write_text(json.dumps(invalid, ensure_ascii=False), encoding="utf-8")
                            self.cli(*submit, status=1)
                        path.write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
                        self.cli(*submit)
                        self.cli(*submit, status=1)
                result = self.cli("collect", "--search-id", search["search_id"])
                self.assertEqual(result["freshness"], "current")
                self.assertEqual([doc["doc_link_id"] for doc in result["documents"]],
                                 [dlid(3)] if match else [])
                if match:
                    self.assertEqual(result["documents"][0]["reason"], japanese_reason)
                self.assertFalse(path.exists())
            incomplete = self.assert_action(self.query("--scope", "specs"),
                                            "specs", "invoke_query_worker")
            error = self.cli("collect", "--search-id", incomplete["search_id"], status=3)
            self.assertTrue(error["errors"])
            self.assertNotIn("documents", error)
            self.assertEqual(self.snapshot(), before)
            self.assertEqual(fake.requests, [])
            self.assertEqual(fake.probes, 0)

    def test_management_targets_actual_key_and_worktree_series(self):
        self.git("add", ".")
        self.git("commit", "-m", "test fixture")
        worktree = self.root.parent / "other"
        self.git("worktree", "add", "-b", "topic/sample", str(worktree), "HEAD")
        with FakeMcp() as fake:
            self.connect(fake)
            self.assert_action(self.cli("build", "--scope", "specs"), "specs", "done")
            self.assert_action(
                self.cli("build", "--scope", "specs", root=worktree, cwd=worktree),
                "specs", "done",
            )
            first, second = fake.requests_for("sync_documents")
            key = first["key"]
            self.assertEqual(second["key"], key)
            self.assertNotEqual(first["series"], second["series"])
            indexes = self.cli("db", "list")["indexes"]
            self.assertEqual(indexes, [{"key": key, "series": sorted([first["series"], second["series"]])}])

            self.cli("db", "trash", "--key", key)
            self.assertEqual(self.cli("db", "list")["indexes"], [])
            self.assertEqual(self.cli("db", "trashed")["indexes"], [{"key": key}])
            self.cli("db", "restore", "--key", key)
            self.assertEqual(self.cli("db", "list")["indexes"], indexes)
            wrong = self.cli("db", "delete-series", "--key", key, "--series", "missing-branch")
            self.assertEqual(wrong["results"][0]["status"], "not_present")
            self.assertEqual(fake.requests_for("delete_series"), [])
            deleted = self.cli("db", "delete-series", "--key", key, "--series", first["series"])
            self.assertEqual(deleted["results"][0]["status"], "deleted")
            self.assertEqual(self.cli("db", "list")["indexes"],
                             [{"key": key, "series": [second["series"]]}])
            self.assert_action(self.query("--scope", "specs"), "specs", "docdb_result")
            self.assert_action(self.query("--scope", "specs", root=worktree),
                               "specs", "docdb_result")

    def test_remote_and_branch_namespace_is_used_on_shared_docdb(self):
        self.git("remote", "add", "origin", "https://github.com/example/sample.git")
        clone = self.root.parent / "clone"
        clone.mkdir()
        self.git("-C", str(clone), "init", "--initial-branch=sample", "--template=")
        self.git("-C", str(clone), "remote", "add", "origin", "git@github.com:Example/Sample.git")
        original = self.cli("db", "generic", "list")
        same = self.cli("db", "generic", "list", root=clone, cwd=clone)
        self.assertEqual((same["key"], same["series"]), (original["key"], "sample"))
        self.git("-C", str(clone), "remote", "set-url", "origin", "git@github.com:other/sample.git")
        foreign = self.cli("db", "generic", "list", root=clone, cwd=clone)
        self.assertNotEqual(foreign["key"], original["key"])

        with FakeMcp() as fake:
            self.connect(fake)
            self.cli("build", "--scope", "specs")
            self.cli("db", "generic", "add", SPEC)
            self.git("switch", "-c", "topic/change")
            self.assertEqual(self.cli("db", "generic", "list")["count"], 0)
            self.query("--scope", "specs")
            self.cli("db", "generic", "add", ADR)
            normal, generic, switched, added = fake.requests_for("sync_documents")
            self.assertEqual(normal["key"], switched["key"])
            self.assertEqual(generic["key"], added["key"])
            self.assertEqual((normal["series"], switched["series"]), ("sample", "topic/change"))
            self.assertEqual((generic["series"], added["series"]), ("sample", "topic/change"))
            refused = self.cli("db", "trash", "--key", generic["key"], root=clone, cwd=clone, status=1)
            self.assertEqual(refused["status"], "foreign_key")
            self.assertEqual(fake.requests_for("trash_index"), [])

    def test_generic_manifest_lifecycle_and_fallback_isolated_from_project(self):
        extra = self.write("materials/example.txt", "用語 needle needle\n")
        ignored = self.write("materials/ignored.bin", "needle\n")
        with FakeMcp() as fake:
            port = self.connect(fake)
            self.cli("build", "--scope", "specs")
            before = self.snapshot()
            project = fake.requests_for("sync_documents")[0]
            added = self.cli("db", "generic", "add", str(extra.parent))
            self.assertEqual((added["status"], added["total"]), ("done", 1))
            generic = fake.requests_for("sync_documents")[-1]
            self.assertNotEqual(project["key"], added["key"])
            self.assertEqual(generic["documents"], [{"path": str(extra), "local_path": str(extra)}])
            manifest = self.cli("db", "generic", "list")
            self.assertEqual(manifest["documents"], [str(extra)])

            fake.query_results[added["key"]] = [{"path": str(extra)}]
            found = self.cli("db", "generic", "query", "--query", "needle", "--mode", "lex",
                             "--top-n", "3", "--literal", "needle")
            self.assertEqual(found["backend"], "doc-db")
            self.assertEqual(found["results"], [{"path": str(extra)}])
            asked = fake.requests_for("query")[-1]
            self.assertEqual((asked["mode"], asked["top_n"], asked["literals"]),
                             ("lex", 3, ["needle"]))

            port.unlink()
            fallback = self.cli("db", "generic", "query", "--query", "unmatched",
                                "--fallback-term", "needle")
            self.assertEqual(fallback["backend"], "grep")
            self.assertEqual(fallback["results"],
                             [{"path": str(extra), "matched_terms": ["needle"], "match_count": 2}])
            self.connect(fake)
            self.assertEqual(self.cli("db", "generic", "resync")["total"], 1)
            removed = self.cli("db", "generic", "remove", str(extra))
            self.assertEqual((removed["removed"], removed["total"]), (1, 0))
            self.assertEqual(fake.requests_for("sync_documents")[-1]["documents"], [])
            self.assertEqual(self.cli("db", "generic", "query", "--query", "needle")["status"],
                             "empty")
            self.assertTrue(extra.exists())
            self.assertTrue(ignored.exists())
            self.assertEqual(self.snapshot(), before)
            self.assert_action(self.query("--scope", "specs"), "specs", "docdb_result")
