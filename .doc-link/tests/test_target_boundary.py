import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".doc-link/scripts"))

import resolve_doc_structure
from doc_link import target_spec


class TargetBoundaryTest(unittest.TestCase):
    def setUp(self):
        area = ROOT / ".temp"
        area.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=area)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, name):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# 文書\n", encoding="utf-8")
        return path

    def test_scoped_glob_never_lists_an_unrelated_tree(self):
        self.write("docs/specs/example/design/spec.md")
        self.write("docs/specs/example/plan/ignored.md")
        self.write("other/design/outside.md")
        spec = target_spec.TargetSpec(key="specs", dirs=("docs/specs/**/design",))
        original = target_spec.os.listdir

        def guarded(path):
            self.assertTrue(Path(path).is_relative_to(self.root / "docs/specs"))
            return original(path)

        with patch.object(target_spec.os, "listdir", side_effect=guarded):
            result = target_spec.expand(spec, self.root)
        self.assertEqual(result.files, ["docs/specs/example/design/spec.md"])

    def test_fixed_exclusions_and_a_literal_file_exclusion(self):
        self.write(".agents/skills/official/SKILL.md")
        self.write(".doc-link/local/private.md")
        self.write("docs/ignored.md")
        self.write("docs/reference/hidden.md")
        self.write("docs/reference-guides/guide.md")
        spec = target_spec.TargetSpec(
            key="docs", dirs=(".",), paths=(".agents/skills/official/SKILL.md", "docs/ignored.md"),
            exclude=("ignored.md", "docs/reference"),
        )
        result = target_spec.expand(spec, self.root)
        self.assertEqual(result.files, ["docs/reference-guides/guide.md"])
        self.assertEqual(
            {(problem.path, problem.reason) for problem in result.problems},
            {(".agents/skills/official/SKILL.md", "fixed_excluded"), ("docs/ignored.md", "excluded")},
        )

    def test_follow_never_leaves_project_or_follows_into_fixed_exclusions(self):
        hidden = self.write(".doc-link/local/hidden.md")
        self.write("docs/visible.md")
        try:
            (self.root / "docs/alias.md").symlink_to(hidden)
            (self.root / "docs/alias-dir").symlink_to(hidden.parent, target_is_directory=True)
            (self.root / "docs/outside").symlink_to(self.root.parent, target_is_directory=True)
        except (NotImplementedError, OSError) as exc:
            self.skipTest(f"シンボリックリンクを作れない: {exc}")
        spec = target_spec.TargetSpec(
            key="docs", dirs=("docs", "docs/alias-dir", "docs/outside"),
            follow_symlinks=True,
        )
        result = target_spec.expand(spec, self.root)
        self.assertEqual(result.files, ["docs/visible.md"])
        self.assertIn("docs/outside", [problem.path for problem in result.problems])

    def test_inline_yaml_comments_and_directory_boundary(self):
        config = resolve_doc_structure.parse_config(
            'rules:\n  root_dirs: # 範囲\n    - docs/ # 対象\n'
            '    - "docs/has # literal/" # コメント\n'
            '  patterns:\n    exclude: [docs/reference] # 除外\n'
        )
        self.assertEqual(config["rules"]["root_dirs"], ["docs/", "docs/has # literal/"])
        self.assertEqual(config["rules"]["patterns"]["exclude"], ["docs/reference"])
        self.assertFalse(resolve_doc_structure.is_excluded(
            self.root / "docs/reference-guides/a.md", self.root, ["docs/reference"]
        ))
        self.assertTrue(resolve_doc_structure.is_excluded(
            self.root / "docs/reference/a.md", self.root, ["docs/reference"]
        ))

    def test_excluded_directories_are_not_listed_for_globs(self):
        private = self.write("docs/private/guide.md")
        self.write("docs/group/private/guide.md")
        self.write("docs/group/public/guide.md")
        original = target_spec.os.listdir

        def guarded(path):
            self.assertNotIn("private", Path(path).relative_to(self.root).parts)
            return original(path)

        with patch.object(target_spec.os, "listdir", side_effect=guarded):
            result = target_spec.expand(target_spec.TargetSpec(
                key="docs", dirs=("docs/**",), paths=(str(private.relative_to(self.root)),),
                exclude=("docs/**/private",),
            ), self.root)
        self.assertEqual(result.files, ["docs/group/public/guide.md"])
        self.assertIn(
            ("docs/private/guide.md", "excluded"),
            {(p.path, p.reason) for p in result.problems},
        )

    def test_following_links_cannot_bypass_an_exclusion_or_reenter_a_cycle(self):
        private = self.write("docs/private/guide.md")
        self.write("docs/guides/guide.MD")
        self.write("docs/guides/notes.markdown")
        (self.root / "docs/alias.md").symlink_to(private)
        (self.root / "docs/guides/loop").symlink_to(self.root / "docs", target_is_directory=True)
        result = target_spec.expand(target_spec.TargetSpec(
            key="docs", dirs=("docs",), exclude=("docs/private",), follow_symlinks=True,
        ), self.root)
        self.assertEqual(result.files, ["docs/guides/guide.MD"])

    def test_unreadable_directory_does_not_hide_accessible_targets(self):
        self.write("docs/denied/guide.md")
        self.write("docs/public/guide.md")
        original = target_spec.os.listdir

        def guarded(path):
            if Path(path).name == "denied":
                raise PermissionError("テスト用の読み取り失敗")
            return original(path)

        with patch.object(target_spec.os, "listdir", side_effect=guarded):
            result = target_spec.expand(target_spec.TargetSpec(
                key="docs", dirs=("docs", "docs/denied"),
            ), self.root)
        self.assertEqual(result.files, ["docs/public/guide.md"])
        self.assertEqual([(p.path, p.reason) for p in result.problems], [
            ("docs/denied", "unreadable"),
        ])

    def test_normalization_and_persisted_form_do_not_depend_on_argument_order(self):
        spec = target_spec.parse_target_arguments(
            root=self.root, key="docs",
            paths=["./docs/sub/../guide.MD", str(self.root / "docs/guide.MD")],
            dirs_json='["docs/examples", "docs"]', exclude=["docs/private"],
        )
        reordered = target_spec.parse_target_arguments(
            root=self.root, key="docs",
            paths_json='["docs/guide.MD"]',
            dirs=["docs", "./docs/examples"], exclude_json='["docs/private"]',
        )
        self.assertEqual(spec.paths, ("docs/guide.MD",))
        self.assertEqual(spec.to_dict(), reordered.to_dict())

    def test_invalid_target_forms_do_not_reach_directory_expansion(self):
        bad_inputs = (
            {"paths": ["../outside.md"]},
            {"dirs": ["../outside"]},
            {"dirs": ["docs"], "exclude": ["../outside"]},
            {"paths_json": '[1]'},
            {"paths_json": '[""]'},
            {"dirs_json": "[]"},
            {"exclude": ["docs/private"]},
            {"paths_file": "unused.json", "dirs": ["docs"]},
        )
        for args in bad_inputs:
            with self.subTest(args=args), self.assertRaises(target_spec.TargetSpecError):
                target_spec.parse_target_arguments(root=self.root, key="docs", **args)
