import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import lzss


class TestLzss(unittest.TestCase):
    def test_empty(self):
        comp = lzss.compress(b"")
        dec, used = lzss.decompress(comp)
        self.assertEqual(dec, b"")
        self.assertEqual(used, len(comp))

    def test_short_and_rle(self):
        for data in (
            b"A",
            b"AB",
            b"ABC",
            b"A" * 500,
            b"ABCD" * 200,
            bytes(range(256)) * 20,
            (b"The Airs " + b"\x00" * 17 + b"Tapler!") * 300,
        ):
            comp = lzss.compress(data)
            dec, used = lzss.decompress(comp)
            self.assertEqual(dec, data)
            self.assertEqual(used, len(comp))

    def test_ring_wrap_around_zero(self):
        # Crosses the 4096-byte ring boundary (rpos wraps through index 0)
        data = bytes((i * 37 + (i >> 5)) & 0xFF for i in range(4080)) + b"XYZ" * 40 + bytes(range(64)) * 20
        comp = lzss.compress(data)
        dec, used = lzss.decompress(comp)
        self.assertEqual(dec, data)
        self.assertEqual(used, len(comp))

    def test_dp_and_preset_roundtrip(self):
        preset = b"The Airs Tapler skycraft Cannonball Welcand Haiso Hills " * 20
        preset = preset[:1024]
        for data in (
            b"",
            b"The Airs Tapler skycraft Cannonball!",
            b"A" * 400 + b"Welcand Haiso Hills" * 30,
            bytes((i * 41) & 0xFF for i in range(5000)) + b"The Airs Tapler" * 20,
        ):
            comp = lzss.compress_dp(data, preset=preset)
            dec, used = lzss.decompress(comp, preset=preset)
            self.assertEqual(dec, data)
            self.assertEqual(used, len(comp))
            # Original streams without preset still decompress identically with preset loaded!
            comp_orig = lzss.compress(data)
            dec_orig, used_orig = lzss.decompress(comp_orig, preset=preset)
            self.assertEqual(dec_orig, data)
            self.assertEqual(used_orig, len(comp_orig))

    def test_exe_block_if_present(self):
        exe = ROOT / "work" / "disc" / "tree" / "SLPS_019.16"
        if not exe.is_file():
            return
        raw_exe = exe.read_bytes()
        # 0x800AAC24 (in-game save messages, file offset 0x09B424)
        dec, orig_len = lzss.decompress(raw_exe, 0x09B424)
        self.assertEqual(len(dec), 2376)
        comp = lzss.compress(dec)
        dec2, used2 = lzss.decompress(comp)
        self.assertEqual(dec2, dec)
        self.assertEqual(used2, len(comp))
        self.assertLessEqual(len(comp), orig_len + 16)


if __name__ == "__main__":
    unittest.main()
