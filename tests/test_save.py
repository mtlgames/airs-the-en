"""Unit tests for tools/debug/save.py (PS1 memory card layout & Airs checksum)."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "debug"))
import save as airs_save  # noqa: E402


def make_dummy_mcd() -> bytes:
    mcd = bytearray(airs_save.MCD_SIZE)
    mcd[0:2] = b"MC"
    # Slot 1 directory entry
    d = 128
    mcd[d] = 0x51
    struct.pack_into("<I", mcd, d + 4, 0x2000)
    struct.pack_into("<H", mcd, d + 8, 0xFFFF)
    fname = b"BISLPS-0191600000000A"
    mcd[d + 0x0A : d + 0x0A + len(fname)] = fname
    airs_save.fix_mc_directory_xors(mcd)
    # Slot 1 SC header
    b = airs_save.BLOCK_SIZE
    mcd[b : b + 4] = b"\x53\x43\x11\x01"
    sv = airs_save.AirsSave(mcd, 1)
    return sv.finalize()


class TestSaveEditor(unittest.TestCase):
    def test_checksum_and_edits(self):
        base = make_dummy_mcd()
        sv = airs_save.AirsSave(base)
        sv.set_town(7, 7, 2)
        sv.set_air(999999)
        sv.set_fame(88)
        sv.set_crew_level(50, stats=999, exp=123456)
        sv.set_inventory([0, 1, 2, 231], qty=5)
        sv.set_flag(0x144, True)
        sv.set_flag(0x2C4, True)
        sv.set_flag(0x144, False)
        sv.set_name(0, "WWWWWW")
        sv.set_name(3, "Jet01")
        sv.unlock_all_news()
        out = sv.finalize()

        ok, actual, stored = airs_save.verify_slot(out, 1)
        self.assertTrue(ok)
        self.assertEqual(actual, stored)

        sv2 = airs_save.AirsSave(out)
        s = sv2.summary()
        self.assertEqual(s["town"], 7)
        self.assertEqual(s["air"], 999999)
        self.assertEqual(s["fame"], 88)
        self.assertEqual(s["levels"], [50, 50, 50])
        self.assertEqual(s["inventory_count"], 4)
        self.assertEqual(sv2._u8(0x3E8), 5)
        self.assertEqual(sv2._u8(0x3E8 + 3), 5)
        self.assertEqual(sv2._u8(0x3E8 + 4), 0)
        self.assertFalse(sv2.get_flag(0x144))
        self.assertTrue(sv2.get_flag(0x2C4))
        self.assertTrue(sv2.get_flag(0x80))
        self.assertTrue(sv2.get_flag(0xFF))
        # Check directory XOR preserved
        self.assertEqual(out[128 + 127], airs_save.xor_frame(out[128:256]))
        # Check BE-SJIS player name written into SC header (+0x0E)
        self.assertEqual(out[airs_save.BLOCK_SIZE + 0x0E : airs_save.BLOCK_SIZE + 0x1A], b"\x82\x76" * 6)


if __name__ == "__main__":
    unittest.main()
