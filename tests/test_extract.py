"""Phase 4 coverage, source protection and roundtrips on the pinned original."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import check_rom
import disc
import extract
from textcodec import Codec, swap_words


class TestExtract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.codec = Codec({name: (ROOT / "tbl" / f"{name}.tbl").read_text(encoding="utf-8").splitlines()
                           for name in ("jp", "bitmap")})

    def test_original_ranges_and_roundtrips(self):
        check_rom.check()
        counts = extract.extract(disc.unpack(extract.ROM), ROOT, check=True)
        self.assertEqual(counts, dict(scripts=2532, bytes=2278672, glyphs=570789, ops=243836,
                                      fixed_bytes=59128, dialogue=23090, bitmap=910, le=601, be=1))

    def test_mixed_records(self):
        def load(name):
            return json.loads((ROOT / "script" / f"{name}.json").read_text(encoding="utf-8"))

        battle = load("battle")["entries"]
        self.assertEqual(Counter(row["box"] for row in battle),
                         dict(rewards=3, inventory_full=3, level_up=4, battle_skills=42, attacks=26))
        self.assertEqual(battle[10]["jp"], "りだつ１")
        self.assertEqual(battle[10]["offset"], 0x33E6 - 0x3358)
        self.assertEqual(battle[-1]["jp"], "ラストキャノン ")
        self.assertEqual(load("retire")["entries"][0]["jp"], "リタイア")
        self.assertEqual(load("save_slots")["entries"][1]["jp"].strip(), "あいています。")
        npc = load("npc")
        self.assertEqual(len(npc["entries"]), 254)
        for pos in npc["town_offsets"]:
            self.assertEqual(npc["entries"][pos // 8]["jp"], "アイラン    ")
            self.assertEqual(npc["entries"][pos // 8]["status"], "data")
        self.assertEqual(load("keyboard")["entries"][23]["jp"], "アルファベットＲ１[F8]")

    def test_controls_and_branch_targets_after_end(self):
        raw = "Ⅲ００００Ⅲ０７５９β０１εα０１π　！？￥★Ｇγ１β０１".encode("cp932")
        blocks = {12: extract.Block(extract.EXE, 0, raw)}
        doc = extract.dialogue_doc("res", 100, blocks, self.codec, "fr", Counter())
        row, = doc["entries"]
        self.assertEqual(row["box"], "choice")
        self.assertEqual(row["jp"], "　！？[n][name:G]")
        self.assertEqual(row["fr"], "")
        self.assertIn("[end][label:01]", doc["scripts"][0]["layout"][0])
        extract.verify(doc, blocks, self.codec)
        doc["scripts"][0]["layout"].pop()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            extract.verify(doc, blocks, self.codec)
        with self.assertRaisesRegex(ValueError, "truncated"):
            list(self.codec.dialogue(raw[:-2], Counter()))

    def test_variants_and_padding(self):
        for raw, encoding, expected in [
            (b"\x00\xb7\xf8", "bitmap", " [B7][F8]"),
            (swap_words("　Ⅰ／".encode("cp932")), "le", "　[pad]／"),
            (b"\x81\x87", "be", "♥"),
        ]:
            text = self.codec.fixed(raw, encoding)
            self.assertEqual(text, expected)
            self.assertEqual(self.codec.encode(text, encoding), raw)

    def test_gap_and_edit_protection(self):
        block = extract.Block(extract.EXE, 0, b"\x01\x02\x03\xff")
        doc = extract.fixed_doc(block, "bitmap", [("test", 1, 4, 1, True)], self.codec, "en")
        edited = deepcopy(doc)
        edited["entries"][0].update(en="OK", notes="reviewed")
        extract.compare(edited, doc, "en")
        edited["entries"][0]["jp"] = "あ"
        with self.assertRaisesRegex(ValueError, "changed jp"):
            extract.compare(edited, doc, "en")
        doc["data"].pop(0)
        with self.assertRaisesRegex(ValueError, "gap"):
            extract.verify(doc, block, self.codec)
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first.json"
            existing = Path(tmp) / "translated.json"
            existing.write_text("edited", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                extract.write_sources({first: "a", existing: "b"})
            self.assertFalse(first.exists())
            self.assertEqual(existing.read_text(encoding="utf-8"), "edited")
