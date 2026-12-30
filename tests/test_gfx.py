"""The lettered sheets say what the script says."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import batches
import gfx


class LabelTest(unittest.TestCase):
    def test_labels_follow_the_glossary(self):
        bad = {p.stem: b for p in gfx.ROWS.glob("*.tsv") if (b := gfx.term_problems(p.stem))}
        self.assertEqual(bad, {})

    def test_a_wrong_label_is_caught(self):
        self.assertIn("大会施設 -> race center", " ".join(gfx.label_problems("大会施設", "Race Facilities", batches.glossary())))
        self.assertEqual(gfx.label_problems("大会施設", "Race[n]Center", batches.glossary()), [])


if __name__ == "__main__":
    unittest.main()
