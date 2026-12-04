"""DLID の書式と衝突時の引き直しを検証する。"""

import sys
import unittest
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".doc-link" / "scripts"))

from doc_link import embed_plan
from doc_link.dlid import issue_dlid
from doc_link.markdown_reader import is_dlid


class DlidFormatsTest(unittest.TestCase):
    def setUp(self):
        area = ROOT / ".doc-link" / "local" / "tests"
        area.mkdir(parents=True, exist_ok=True)
        self.root = Path(self.enterContext(TemporaryDirectory(dir=area)))

    def test_exact_formats(self):
        self.assertTrue(is_dlid("DLID-000000000001"))
        self.assertTrue(is_dlid("d~7k3m2x"))
        for value in ("d~7k3m2", "d~7k3m2xx", "d~7K3m2x", "d~7k3m2o", "DLID-000001"):
            self.assertFalse(is_dlid(value), value)

    def test_both_formats_retry_used_ids_without_touching_other_files(self):
        for spelling, prefix, digits in (("long", "DLID-", 12), ("short", "d~", 6)):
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
        text = "# 見出し d~000001\n"
        path.write_text(text, encoding="utf-8")
        with self.assertRaises(embed_plan.PlanFailure) as failure:
            embed_plan.build_plan(self.root, ["target.md"], issue=lambda: "d~000001")
        self.assertEqual(failure.exception.kind, embed_plan.FAILURE_ISSUANCE)
        self.assertEqual(path.read_text(encoding="utf-8"), text)
