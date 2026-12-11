"""文書スキルが呼ぶ Agent の定義と共通手順の配置を検証する。"""

from pathlib import Path
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[2]


class AgentDefinitionsTest(unittest.TestCase):
    def test_codex_agents_reference_same_worker_instructions_as_claude(self):
        for skill, role, command in (
            ("docs-query", "query-worker", "worker-query"),
            ("docs-build-index", "toc-updater", "worker-build"),
        ):
            with self.subTest(role=role):
                source = f".claude/agents/{role}.md"
                with (ROOT / f".codex/agents/{role}.toml").open("rb") as file:
                    definition = tomllib.load(file)
                self.assertEqual(definition["name"], role)
                self.assertTrue(definition["description"].strip())
                self.assertIn(f"`{source}`", definition["developer_instructions"])
                self.assertIn(f".doc-link/scripts/docs.py {command}",
                              (ROOT / source).read_text(encoding="utf-8"))
                operations = ROOT / f".agents/skills/{skill}/references/operations.md"
                self.assertIn(f"`{role}`", operations.read_text(encoding="utf-8"))
