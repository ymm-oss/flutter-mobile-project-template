"""公開 CLI から DLID の対象範囲、書き込み、索引、参照検査を検証する。"""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".doc-link" / "scripts"
SPEC = "docs/specs/example/requirements/requirements.md"
ADR = "docs/specs/example/adr/decision.md"
RULE = "docs/rule.md"
EXCLUDED = ("docs/reference/reference.md", "docs/specs/example/plan/plan.md")
ADDED = "docs/specs/example/requirements/addition.md"
MOVED = "docs/specs/example/requirements/moved.md"
PROJECT_SCOPES = ("--scope", "specs", "--scope", "rules")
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


def markdown(title, number, body="サンプル文書です。"):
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
        )
        self.git("init", "--initial-branch=sample", "--template=")
        self.write(".doc_structure.yaml", LAYOUT)
        self.write(SPEC, markdown("Requirements", 1, f"See [decision].\n\n{LINK}"))
        self.write(ADR, markdown("Decision", 3))
        self.write(RULE, markdown("Rule", 5))
        for path in EXCLUDED:
            self.write(path, "# 対象外の文書\n")

    def write(self, name, content):
        path = self.root / name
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

    def run_gateway(self, *args, cwd=None, random_values=None):
        argv = [str(SCRIPTS / "docs.py"), "--project-root", str(self.root), *map(str, args)]
        if random_values is not None:
            argv = ["-c", """
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

values = json.loads(sys.argv.pop(1))
sys.argv.pop(0)
sys.path.insert(0, str(Path(sys.argv[0]).parent))
with patch("secrets.randbits", side_effect=values):
    runpy.run_path(sys.argv[0], run_name="__main__")
""", json.dumps(random_values), *argv]
        return subprocess.run(
            [sys.executable, *argv],
            cwd=cwd or self.root, env=self.env, encoding="utf-8", capture_output=True, timeout=20,
        )

    def cli(self, *args, status=0, **kwargs):
        result = self.run_gateway(*args, **kwargs)
        diagnostics = f"{result.args!r}\nstdout: {result.stdout}\nstderr: {result.stderr}"
        self.assertEqual(result.returncode, status, diagnostics)
        try:
            return json.loads(result.stdout)
        except ValueError:
            self.fail(f"JSON 応答を取得できません: {diagnostics}")

    def scope(self, operation, *args, key="specs", status=0):
        return self.cli(operation, *args, status=status)["scopes"][key]

    def detail(self, response):
        path = Path(response["detail_path"])
        self.assertTrue(path.is_relative_to(self.root / ".doc-link/local"))
        return self.read_json(path)

    def snapshot(self):
        return {
            str(path.relative_to(self.root)): path.read_bytes()
            for path in self.root.rglob("*")
            if path.is_file() and not path.is_symlink()
            and path.relative_to(self.root).parts[0] != ".git"
            and not path.is_relative_to(self.root / ".doc-link/local")
        }

    def markdown_snapshot(self):
        return {name: content for name, content in self.snapshot().items() if name.endswith(".md")}

    def test_invalid_origin_line_is_rejected_without_writing(self):
        baseline = self.snapshot()
        for line in ("0", "-1", "²", "9" * 10000):
            with self.subTest(line=line[:8]):
                result = self.cli(
                    "embed-dlid", "--key", "manual", "--paths", RULE,
                    "--origin", dlid(6), RULE, "section", line, status=1,
                )
                errors = result["scopes"]["manual"]["errors"]
                self.assertIn("1 以上の整数", " ".join(errors))
                self.assertNotIn("Traceback", " ".join(errors))
                self.assertEqual(self.snapshot(), baseline)

    def test_non_utf8_paths_file_is_rejected_without_writing(self):
        paths = self.write("paths.json", "")
        paths.write_bytes(b'["\xff"]')
        baseline = self.snapshot()
        result = self.cli(
            "embed-dlid", "--key", "manual", "--paths-file", paths, status=1,
        )
        self.assertIn("--paths-file を読めない", " ".join(result["errors"]))
        self.assertEqual(self.snapshot(), baseline)

    def test_gateway_uses_explicit_root_from_another_working_directory(self):
        self.write(ADDED, "# 追加の仕様\n")
        result = self.cli("check-dlid", "--scope", "specs", cwd=self.root.parent)
        self.assertEqual(result["scopes"]["specs"]["counts"]["missing_document_id"], 1)

    def test_gateway_does_not_expose_removed_commands(self):
        for command in (
            "backend", "build", "index-docs", "check-toc", "query", "query-docs",
            "db", "worker-build", "worker-query", "collect", "abandon-build",
        ):
            with self.subTest(command=command):
                result = self.run_gateway(command)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("invalid choice", result.stderr)

    def test_issue_dlid_does_not_write_and_uses_configured_format(self):
        self.write(".doc-link/tocs/specs.json", "壊れた旧索引")
        for kind, prefix in (("short", "dl-"), ("long", "DLID-")):
            with self.subTest(kind=kind):
                self.write(".doc-link/config.json", json.dumps({"dlid_format": kind}))
                before = self.snapshot()
                result = self.cli("issue-dlid", *PROJECT_SCOPES, "--count", "3")
                self.assertEqual(result["dlid_format"], kind)
                self.assertEqual(len(set(result["dlids"])), 3)
                self.assertTrue(all(value.startswith(prefix) for value in result["dlids"]))
                self.assertEqual(self.snapshot(), before)
                self.assertFalse((self.root / ".doc-link/local").exists())

    def test_issue_dlid_retries_a_collision_in_other_registered_scopes(self):
        self.cli("index-dlid", "--scope", "rules")
        # 索引にない新規文書も、登録したディレクトリの現物として衝突の照合に使う。
        self.write("docs/new-rule.md", "---\ndoc_link_id: dl-000001\n---\n# New rule\n")
        before = self.snapshot()
        issued = self.cli("issue-dlid", "--scope", "specs", random_values=[1, 2])
        self.assertEqual(issued["dlids"], ["dl-000002"])
        self.assertEqual(self.snapshot(), before)

    def test_find_referrers_reports_uses_not_definitions_or_inline_links(self):
        self.write(SPEC, markdown(
            "Requirements", 1,
            f'See [decision] and [decision][].\n'
            f'See [inline](../adr/decision.md "{dlid(3)}").\n'
            f'`[decision]` ![image][decision]\n\n{LINK}\n{LINK}',
        ))
        self.write(".doc-link/tocs/specs.json", "壊れた旧索引")
        before = self.snapshot()
        result = self.scope(
            "find-referrers", "--key", "changed", "--paths", SPEC,
            "--dlids", dlid(3), dlid(3), "dl-000000", key="changed",
        )
        self.assertEqual(result["summary"]["sites"], 1)
        self.assertEqual(result["summary"]["unreferenced_dlids"], 1)
        detail = self.detail(result)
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
        result = self.scope("check-links", "--key", "changed", "--paths", SPEC, RULE, key="changed")
        findings = self.detail(result)["findings"]
        self.assertEqual(sum(f["category"] == "self_fragment_unresolved" for f in findings), 2)
        self.assertEqual(
            [f["current_anchor"] for f in findings if "current_anchor" in f],
            [f"requirements-{dlid(2).lower()}"] * 2,
        )
        self.assertEqual(self.snapshot(), before)

    def test_local_runtime_is_not_scanned_or_indexed(self):
        private = self.write(".doc-link/local/work/private.md", "# ローカルデータ\n")
        (self.root / "private.md").symlink_to(private)
        args = ("--key", "explicit", "--dirs", ".")
        result = self.scope("check-dlid", *args, key="explicit")
        self.assertEqual(result["counts"]["missing_document_id"], len(EXCLUDED))
        indexed = self.scope("index-dlid", *args, key="explicit")
        self.assertEqual(indexed["excluded_counts"]["missing"], len(EXCLUDED))
        self.assertEqual(private.read_bytes(), "# ローカルデータ\n".encode())
        self.assertFalse((self.root / ".temp").exists())

    def test_missing_unregistered_and_legacy_all_targets_are_rejected(self):
        self.write(ADDED, "# 追加の仕様\n")
        saved = self.write("target.json", '{"mode":"all"}')
        before = self.snapshot()
        for operation, extra in (
            ("embed-dlid", ()), ("index-dlid", ()), ("check-dlid", ()),
            ("check-links", ()), ("check-dlid-index", ()), ("check-impact", ()),
            ("find-referrers", ("--dlids", dlid(3))), ("issue-dlid", ()),
            ("resolve-dlid", (dlid(3),)),
        ):
            for selection in ((), ("--key", "unregistered"), ("--target-file", saved), ("--all",)):
                with self.subTest(operation=operation, selection=selection):
                    result = self.run_gateway(operation, *selection, *extra)
                    self.assertIn(result.returncode, (1, 2), result.stdout + result.stderr)
                    self.assertNotIn("Traceback", result.stdout + result.stderr)
                    if result.returncode == 1:
                        self.assertTrue(json.loads(result.stdout)["errors"])
                    else:
                        self.assertIn(selection[:1], (("--all",), ("--target-file",)))
                        self.assertIn(selection[0], result.stderr)
        result = self.cli("check-dlid", "--paths", SPEC, status=1)
        self.assertIn("--key", result["errors"][0])
        self.assertEqual(self.snapshot(), before)

    def test_missing_doc_structure_requires_setup_or_explicit_targets(self):
        config = self.root / ".doc_structure.yaml"
        config.unlink()
        source = self.write(ADDED, "# 追加の仕様\n")
        original = source.read_bytes()
        for operation in ("embed-dlid", "index-dlid", "check-dlid", "issue-dlid"):
            with self.subTest(operation=operation):
                result = self.cli(operation, "--scope", "specs", status=1)
                self.assertIn("doc-make-structure", result["errors"][0])
        self.assertFalse(config.exists())
        result = self.scope("check-dlid", "--key", "explicit", "--paths", ADDED, key="explicit")
        self.assertEqual(result["counts"]["missing_document_id"], 1)
        self.assertEqual(source.read_bytes(), original)
        self.cli("check-dlid", status=1)

    def test_registered_key_reuses_targets_and_checks_can_default_to_registered_union(self):
        source = self.write(ADDED, "# 追加の仕様\n")
        unrelated = self.write("README.md", "# 登録範囲外\n")
        args = ("--key", "draft", "--paths", ADDED)
        self.cli("index-dlid", "--scope", "rules")
        self.cli("embed-dlid", *args)
        self.cli("index-dlid", "--key", "draft")
        source.write_text("# DLID を削除\n", encoding="utf-8")
        (self.root / RULE).write_text("# ルールの DLID を削除\n", encoding="utf-8")
        keyed = self.scope("check-dlid", "--key", "draft", key="draft")
        self.assertEqual(keyed["counts"]["missing_document_id"], 1)
        self.assertEqual(self.scope("check-dlid", key="all")["counts"]["missing_document_id"], 2)
        for operation in ("check-links", "check-dlid-index", "check-impact"):
            with self.subTest(operation=operation):
                self.assertIn("all", self.cli(operation)["scopes"])
        self.assertIn("all", self.cli("find-referrers", "--dlids", dlid(3))["scopes"])
        source.write_text("# 再付与する仕様\n", encoding="utf-8")
        self.cli("embed-dlid", "--key", "draft")
        self.assertIn("doc_link_id:", source.read_text(encoding="utf-8"))
        self.assertEqual(unrelated.read_text(encoding="utf-8"), "# 登録範囲外\n")
        self.assertEqual((self.root / RULE).read_text(encoding="utf-8"), "# ルールの DLID を削除\n")

    def test_registered_union_detects_duplicates_that_each_key_alone_cannot(self):
        self.cli("index-dlid", *PROJECT_SCOPES)
        self.write(RULE, markdown("Rule", 1))
        # 同じ ID を持っていても、構成の除外に該当する文書は数えない。
        self.write(EXCLUDED[0], markdown("Excluded", 1))
        baseline = self.snapshot()
        for key in ("specs", "rules"):
            result = self.scope("check-dlid", "--key", key, key=key)
            self.assertEqual(result["counts"]["duplicates"], 0)
        result = self.scope("check-dlid", key="all")
        self.assertEqual(result["counts"]["duplicates"], 2)
        duplicates = self.detail(result)["duplicates"]
        self.assertEqual({entry["dlid"] for entry in duplicates}, {dlid(1), dlid(2)})
        for entry in duplicates:
            self.assertCountEqual([loc["path"] for loc in entry["locations"]], [SPEC, RULE])
        self.assertEqual(self.snapshot(), baseline)

    def test_other_registered_scopes_supply_reference_targets(self):
        args = ("--key", "changed", "--paths", SPEC)
        result = self.scope("check-links", *args, key="changed")
        self.assertEqual(result["summary"]["matched_references"], 0)
        finding, = self.detail(result)["findings"]
        self.assertEqual(finding["absent_reason"], "outside_scope")

        self.write(RULE, markdown("Rule", 5, f'See [missing].\n\n[missing]: nowhere.md "{dlid(7)}"'))
        self.cli("index-dlid", "--scope", "adr", "--scope", "rules")
        before = self.snapshot()
        result = self.scope("check-links", *args, key="changed")
        self.assertEqual(result["summary"]["matched_references"], 1)
        self.assertEqual(self.detail(result)["findings"], [])
        self.assertEqual(self.snapshot(), before)

    def test_registered_union_reports_a_cross_scope_section_change(self):
        self.cli("index-dlid", "--scope", "rules")
        before_section, = self.cli("resolve-dlid", "--key", "rules", dlid(6))["results"]
        recorded = before_section["content_hash"]
        self.write(SPEC, markdown(
            "Requirements", 1,
            f'See [rule].\n\n[rule]: ../../../rule.md#rule-{dlid(6).lower()} "{recorded} {dlid(6)}"',
        ))
        self.cli("index-dlid", "--scope", "specs")
        self.assertEqual(self.scope("check-impact", key="all")["counts"]["referrers"], 0)
        self.write(RULE, markdown("Rule", 5, "この節の本文だけを変更。"))
        self.cli("index-dlid", "--key", "rules")
        before = self.snapshot()
        result = self.scope("check-impact", key="all")
        changed, = self.detail(result)["changed_documents"]
        referrer, = changed["referrers"]
        self.assertEqual(changed["path"], RULE)
        self.assertEqual(referrer["source_path"], SPEC)
        self.assertEqual(referrer["target_section_id"], dlid(6))
        self.assertEqual(referrer["recorded_hash"], recorded)
        self.assertNotEqual(referrer["current_hash"], recorded)
        self.assertEqual(self.snapshot(), before)

    def test_read_only_checks_reject_a_different_target_for_a_registered_key(self):
        self.cli("index-dlid", "--key", "registered", "--paths", SPEC)
        before = self.snapshot()
        for operation, extra in (
            ("check-dlid", ()), ("check-dlid-index", ()), ("check-links", ()),
            ("check-impact", ()), ("find-referrers", ("--dlids", dlid(3))),
        ):
            with self.subTest(operation=operation):
                result = self.scope(
                    operation, "--key", "registered", "--paths", ADR, *extra,
                    key="registered", status=1,
                )
                self.assertIn("文書スコープ", result["errors"][0])
        self.assertEqual(self.snapshot(), before)

    def test_unreadable_markdown_outside_selected_and_registered_targets_is_not_read(self):
        source = self.write(ADDED, "# 追加の仕様\n")
        bad = self.write("docs/bad.md", "")
        bad.write_bytes(b"\xff")
        before = source.read_bytes()
        self.cli("embed-dlid", "--key", "explicit", "--dirs", "docs", status=1)
        self.assertEqual(source.read_bytes(), before)
        result = self.scope("embed-dlid", "--scope", "specs")
        self.assertFalse(any(warning.startswith("docs/bad.md:") for warning in result["warnings"]))
        self.assertNotEqual(source.read_bytes(), before)
        self.assertEqual(bad.read_bytes(), b"\xff")

    def test_exclude_takes_precedence_for_read_and_write(self):
        excluded = self.root / ADR
        excluded.write_bytes(b"\xff")
        source = self.write(ADDED, "# 追加の仕様\n")
        args = ("--key", "changed", "--paths", SPEC, ADR, ADDED,
                "--dirs", "docs/specs", "--exclude", ADR)
        checked = self.scope("check-links", *args, key="changed")
        finding, = self.detail(checked)["findings"]
        self.assertEqual(finding["absent_reason"], "outside_scope")
        embedded = self.scope("embed-dlid", *args, key="changed")
        self.assertIn({"path": ADR, "reason": "excluded"}, embedded["problems"])
        self.assertTrue(source.read_text(encoding="utf-8").startswith("---"))
        self.assertEqual(excluded.read_bytes(), b"\xff")

    def test_config_preserves_other_setting_and_controls_following_links(self):
        source = self.write(ADDED, "# 追加の仕様\n")
        outside = self.write("README.md", "# 対象外\n")
        alias = self.root / "docs/alias.md"
        alias.symlink_to(outside)
        args = ("--key", "linked", "--paths", "docs/alias.md")
        defaults = self.cli("config")
        self.assertEqual((defaults["dlid_format"], defaults["symlinks"]), ("short", "skip"))
        self.assertTrue(self.cli("config", "--dlid-format", "long")["changed"])
        skipped = self.scope("check-dlid", *args, key="linked")
        self.assertEqual(skipped["counts"]["missing_document_id"], 0)

        self.assertTrue(self.cli("config", "--symlinks", "follow")["changed"])
        config = self.root / ".doc-link/config.json"
        self.assertEqual(self.read_json(config), {"dlid_format": "long", "symlinks": "follow"})
        previous = config.read_bytes()
        self.assertFalse(self.cli("config", "--dlid-format", "long", "--symlinks", "follow")["changed"])
        self.assertEqual(config.read_bytes(), previous)
        followed = self.scope("check-dlid", *args, key="linked")
        self.assertEqual(followed["counts"]["missing_document_id"], 1)

        before = self.markdown_snapshot()
        self.cli("embed-dlid", *args, status=1)
        self.assertTrue(alias.is_symlink())
        self.assertEqual(self.markdown_snapshot(), before)
        self.cli("embed-dlid", "--scope", "specs")
        self.assertRegex(source.read_text(encoding="utf-8"), r"doc_link_id: DLID-[0-9a-hjkmnp-tv-z]{12}\n")
        self.assertEqual(outside.read_bytes(), before["README.md"])

    def test_invalid_dlid_config_rejects_writes_before_document_preparation(self):
        self.write(ADDED, "# 追加の仕様\n")
        self.write(".doc-link/config.json", '{"dlid_format":null}')
        before = self.snapshot()
        result = self.cli("embed-dlid", "--scope", "specs", status=1)
        self.assertIn("dlid_format", json.dumps(result, ensure_ascii=False))
        self.assertEqual(self.snapshot(), before)

    def test_duplicate_dlids_require_origin_and_keep_the_original(self):
        duplicate = self.write(ADDED, markdown("Copy", 1))
        args = ("--scope", "specs")
        before = self.snapshot()
        refused = self.scope("embed-dlid", *args, status=3)
        self.assertTrue(refused["duplicates"])
        self.assertEqual(self.snapshot(), before)
        self.cli(
            "embed-dlid", *args,
            "--origin", dlid(1), SPEC, "document", "-",
            "--origin", dlid(2), SPEC, "section", "5",
        )
        self.assertEqual((self.root / SPEC).read_bytes(), before[SPEC])
        self.assertNotIn(dlid(1), duplicate.read_text(encoding="utf-8"))
        self.assertNotIn(dlid(2), duplicate.read_text(encoding="utf-8"))
        counts = self.scope("check-dlid", key="all")["counts"]
        self.assertTrue(all(count == 0 for count in counts.values()), counts)

    def test_embedding_does_not_rewrite_links_in_or_out_of_selected_targets(self):
        old_anchor = f"example-{dlid(2).lower()}"
        source = self.write(ADDED, f"# Example {dlid(2)}\n\n[Same](#{old_anchor})\n")
        inbound = self.write("README.md", f"[Link]({ADDED}#{old_anchor})\n")
        registered = self.write(RULE, markdown("Rule", 5, f"[Link](../{ADDED}#{old_anchor})"))
        self.cli("index-dlid", "--scope", "rules")
        before = self.markdown_snapshot()
        result = self.scope(
            "embed-dlid", "--scope", "specs", "--origin", dlid(2), SPEC, "section", "5",
        )
        self.assertEqual(result["written_counts"]["replaced"], 1)
        self.assertNotEqual(source.read_bytes(), before[ADDED])
        self.assertIn(f"[Same](#{old_anchor})", source.read_text(encoding="utf-8"))
        self.assertEqual(inbound.read_bytes(), before["README.md"])
        self.assertEqual(registered.read_bytes(), before[RULE])
        self.assertEqual(self.markdown_snapshot() | {ADDED: before[ADDED]}, before)
        self.assertTrue(any(warning.startswith(f"{RULE}:") for warning in result["warnings"]))
        self.assertFalse(any(warning.startswith("README.md:") for warning in result["warnings"]))

    def test_short_ids_can_be_indexed_checked_and_resolved_alongside_long_ids(self):
        source = self.write(ADDED, "# 追加の仕様\n")
        before = self.markdown_snapshot()
        self.cli("embed-dlid", "--scope", "specs")
        _, doc_line, _, _, heading = source.read_text(encoding="utf-8").splitlines()
        doc_id = doc_line.split(": ", 1)[1]
        self.assertRegex(doc_id, r"^dl-[0-9a-hjkmnp-tv-z]{6}$")
        self.assertRegex(heading, r"^# 追加の仕様<!-- dl-[0-9a-hjkmnp-tv-z]{6} -->$")
        section_id = heading.removesuffix(" -->").rsplit("<!-- ", 1)[1]
        self.assertEqual(self.markdown_snapshot() | {ADDED: before[ADDED]}, before)

        before_index = self.markdown_snapshot()
        self.cli("index-dlid", "--key", "specs")
        self.assertEqual(self.markdown_snapshot(), before_index)
        results = self.cli("resolve-dlid", "--key", "specs", dlid(1), doc_id, section_id)["results"]
        self.assertEqual([(item["status"], item["path"]) for item in results],
                         [("resolved", SPEC), ("resolved", ADDED), ("resolved", ADDED)])
        self.assertEqual(results[-1]["anchor"], "追加の仕様")
        self.write(SPEC, markdown(
            "Requirements", 1, f'See [target].\n\n[target]: addition.md#追加の仕様 "{section_id}"',
        ))
        links = self.scope("check-links", "--scope", "specs")
        self.assertEqual(links["summary"]["matched_references"], 1)
        self.assertTrue(self.scope("check-dlid", "--scope", "specs")["clean"])
        before = self.snapshot()
        self.cli("embed-dlid", "--scope", "specs")
        self.assertEqual(self.snapshot(), before)

    def test_section_link_reports_moved_path_and_renamed_anchor(self):
        def link(path, anchor):
            return markdown("Requirements", 1, f'See [decision].\n\n[decision]: {path}#{anchor} "{dlid(4)}"')

        def check():
            return self.scope("check-links", "--scope", "specs")

        self.write(SPEC, link("../adr/decision.md", f"decision-{dlid(4).lower()}"))
        self.assertEqual(check()["summary"]["matched_references"], 1)
        moved = "docs/specs/example/adr/moved.md"
        (self.root / ADR).rename(self.root / moved)
        finding, = self.detail(check())["findings"]
        self.assertEqual((finding["category"], finding["current_path"]), ("path_mismatch", moved))

        self.write(moved, markdown("Revised", 3))
        self.write(SPEC, link("../adr/moved.md", f"decision-{dlid(4).lower()}"))
        before = self.snapshot()
        finding, = self.detail(check())["findings"]
        self.assertEqual(finding["category"], "fragment_mismatch")
        self.assertEqual(finding["current_anchor"], f"revised-{dlid(4).lower()}")
        self.assertEqual(self.snapshot(), before)
        self.write(SPEC, link("../adr/moved.md", finding["current_anchor"]))
        self.assertEqual(check()["summary"]["matched_references"], 1)

    def test_dlid_index_reports_new_moved_and_changed_content_then_refreshes(self):
        self.write(".doc-link/tocs/specs.json", "壊れた旧索引")
        self.assertEqual(self.scope("check-dlid-index", "--scope", "specs")["status"], "not_built")
        self.cli("index-dlid", "--scope", "specs")
        self.assertEqual(self.scope("check-dlid-index", "--key", "specs")["status"], "up_to_date")
        indexed, = self.cli("resolve-dlid", "--key", "specs", dlid(1))["results"]
        self.assertEqual(indexed["content_hash_state"], "recorded")
        self.assertRegex(indexed["content_hash"], r"^[0-9a-f]{12}$")
        self.write(SPEC, markdown("Revised", 1, "本文を編集しました。"))
        confirmed, = self.cli("resolve-dlid", "--key", "specs", dlid(1))["results"]
        self.assertEqual(confirmed["content_hash"], indexed["content_hash"])
        (self.root / SPEC).rename(self.root / MOVED)
        (self.root / ADR).unlink()
        added = self.write(ADDED, markdown("Addition", 7))
        before = self.snapshot()
        result = self.scope("check-dlid-index", "--key", "specs")
        self.assertEqual(result["status"], "update_needed")
        detail = self.detail(result)
        changes = {item["doc_link_id"]: item for item in detail["documents"]}
        self.assertEqual(set(changes[dlid(1)]["kinds"]), {"path_changed", "content_changed", "references_changed"})
        self.assertEqual((changes[dlid(1)]["old_path"], changes[dlid(1)]["new_path"]), (SPEC, MOVED))
        self.assertEqual(changes[dlid(7)]["kinds"], ["new"])
        self.assertNotIn(dlid(3), changes)
        section_changes = {item["section_id"]: item["kinds"] for item in detail["sections"]}
        self.assertIn("heading_changed", section_changes[dlid(2)])
        self.assertEqual(self.snapshot(), before)

        old, = self.cli("resolve-dlid", "--key", "specs", dlid(1))["results"]
        self.assertEqual(old["status"], "not_at_recorded_path")
        before = self.markdown_snapshot()
        self.cli("index-dlid", "--key", "specs")
        self.assertEqual(self.markdown_snapshot(), before)
        self.assertEqual(self.scope("check-dlid-index", "--key", "specs")["status"], "up_to_date")
        results = self.cli("resolve-dlid", "--key", "specs", dlid(1), dlid(2), dlid(7), dlid(9))["results"]
        self.assertEqual([(item["status"], item.get("path")) for item in results],
                         [("resolved", MOVED), ("resolved", MOVED), ("resolved", ADDED), ("no_record", None)])
        self.assertEqual(results[1]["anchor"], f"revised-{dlid(2).lower()}")
        self.assertEqual(results[2]["content_hash"], hashlib.sha256(added.read_bytes()).hexdigest()[:12])

    def test_impact_reports_referrer_until_recorded_hash_is_updated_without_toc(self):
        def write_reference(digest):
            self.write(SPEC, markdown("Requirements", 1,
                       f'See [decision].\n\n[decision]: ../adr/decision.md "{digest} {dlid(3)}"'))

        def impact():
            return self.scope("check-impact", "--key", "specs")

        old = hashlib.sha256((self.root / ADR).read_bytes()).hexdigest()[:12]
        write_reference(old)
        self.cli("index-dlid", "--scope", "specs")
        self.assertFalse((self.root / ".doc-link/tocs").exists())
        self.assertEqual(impact()["counts"]["referrers"], 0)
        revised = self.write(ADR, markdown("Decision", 3, "判断を変更しました。"))
        current = hashlib.sha256(revised.read_bytes()).hexdigest()[:12]
        stale = impact()
        self.assertEqual(stale["status"], "update_needed")
        self.assertNotIn("referrers", stale["counts"])
        self.cli("index-dlid", "--key", "specs")
        before = self.snapshot()
        result = impact()
        self.assertEqual(result["counts"]["referrers"], 1)
        changed, = self.detail(result)["changed_documents"]
        referrer, = changed["referrers"]
        self.assertEqual(referrer["source_path"], SPEC)
        self.assertEqual((referrer["recorded_hash"], referrer["current_hash"]), (old, current))
        self.assertEqual(self.snapshot(), before)
        write_reference(current)
        self.assertEqual(impact()["counts"]["referrers"], 0)

    def test_check_impact_does_not_read_an_unrelated_index_record(self):
        args = ("--key", "isolated", "--paths", SPEC)
        self.cli("index-dlid", "--scope", "rules")
        stored = self.root / f".doc-link/documents/{dlid(5)}.json"
        self.assertTrue(stored.is_file())
        original = stored.read_bytes()
        self.write(RULE, markdown("Revised rule", 5))
        self.cli("index-dlid", *args)
        self.assertEqual(stored.read_bytes(), original)
        stored.write_text("broken outside the scope", encoding="utf-8")
        before = self.snapshot()
        result = self.scope("check-impact", "--key", "isolated", key="isolated")
        self.assertEqual(result["status"], "up_to_date")
        self.assertEqual(result["counts"]["changed_documents"], 0)
        self.assertEqual(self.snapshot(), before)
