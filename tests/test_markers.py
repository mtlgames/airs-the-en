"""English spike invariants independent of the emulator tour."""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import latin
import markers
from textcodec import Codec, COMMANDS, swap_words


class TestMarkers(unittest.TestCase):
    def test_pair_font(self):
        data = latin.font()
        self.assertEqual(len(data), 95*16)
        self.assertEqual(data[:16], bytes(16))
        self.assertEqual(len(set(struct.iter_unpack("16s", data))), 95)
        # One column for the original shadow and one clear gutter.
        self.assertFalse(any(row & 3 for row in data))
        self.assertEqual(latin.pairs("A b"), b"A b ")
        self.assertEqual(latin.pairs("  "), b"  ")
        self.assertTrue(all(a*256+b not in COMMANDS for a in range(32, 127) for b in range(32, 127)))
        with self.assertRaises(ValueError):
            latin.pairs("A\nB")
        with self.assertRaises(ValueError):
            latin.pairs("…")

    def test_letter_stems_are_one_pixel(self):
        bold = []
        for code, glyph in enumerate(latin.ASCII, 32):
            rows = bytes.fromhex(glyph)
            if chr(code).isalpha() and any(a == b == c and a & a >> 1 for a, b, c in zip(rows, rows[1:], rows[2:])):
                bold.append(chr(code))
        self.assertEqual(bold, [])

    def test_control_operands(self):
        codec = Codec({k: (ROOT / f"tbl/{k}.tbl").read_text("utf-8").splitlines()
                       for k in ("jp", "bitmap")})
        row = dict(id="example", jp="[color:6][name:￥]あ[n][voice:0][name:0]いい")
        body, _, en = markers.dialogue(row, "ABC", codec)
        self.assertEqual(body, codec.encode("[color:6][name:L]", "dialogue") + b"BC" +
                         codec.encode("[n][voice:0][name:A]", "dialogue") + b"ABCW")
        self.assertEqual(en, r"WWBC\nWWABCW")
        self.assertEqual(markers.name_operand("[name:X]"), "[name:X]")

    def test_fixed_layout(self):
        desc, _, en = markers.fixed(dict(box="item_descs", max=70, jp="　"*35), "A01", "le")
        self.assertEqual(swap_words(desc).decode(), "".join(en.split(r"\n")))
        self.assertEqual([len(line) for line in en.split(r"\n")], [14]*5)
        for box, width, edge, code in [("tabs_right", 10, -1, 0xF8), ("tabs_left", 7, 0, 0xB9)]:
            raw, _, _ = markers.fixed(dict(box=box, max=width, jp=""), "ABC", "bitmap")
            self.assertEqual(len(raw), width)
            self.assertEqual(raw[edge], code)
        title, _ = markers.card_title("ABC")
        self.assertEqual(len(title), 64)
        self.assertEqual(title[10:22], "？？？？？？".encode("cp932"))
        for i in (15, 16, 20, 21, 25, 26, 28, 29, 31):
            self.assertEqual(title[2*i:2*i+2], "０".encode("cp932"))

    def test_bank_limits(self):
        dest = bytearray(b"abcdefgh")
        markers.put(dest, 1, 6, b"ID", "fixture")
        self.assertEqual(dest, b"aID\0\0\0gh")
        with self.assertRaises(ValueError):
            markers.put(dest, 1, 6, b"123456", "fixture")
        self.assertEqual(dest, b"aID\0\0\0gh")
