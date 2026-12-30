"""Unit tests for tools/debug/strview.py queue builder and script stripper."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "debug"))
import strview  # noqa: E402


class TestStrview(unittest.TestCase):
    def test_strip_and_pack(self):
        # Mix flag check (Ⅱ0505), pipe (｜09), goto (β00), text, newline (￥), color (＃3), page (＠), end (｜05)
        raw = (
            b"\x87\x54"                                      # Ⅰ
            b"\x87\x55\x82\x4F\x82\x54\x82\x4F\x82\x54"      # Ⅱ０５０５
            b"\x81\x62\x82\x4F\x82\x58"                      # ｜０９
            b"\x83\xC0\x82\x4F\x82\x4F"                      # β００
            b"\x81\x94\x82\x52"                              # ＃３ (kept)
            + "テスト".encode("cp932")
            + b"\x81\x8F"                                    # ￥ (kept)
            + "ページ１".encode("cp932")
            + b"\x81\x97"                                    # ＠ (kept between pages)
            + "ページ２".encode("cp932")
            + b"\x81\x97"                                    # trailing ＠ (trimmed)
            + b"\x81\x62\x82\x4F\x82\x54"                    # ｜０５ (stripped)
        )
        stripped = strview.strip_script_for_viewer(raw)
        expected = (
            b"\x81\x94\x82\x52"
            + "テスト".encode("cp932")
            + b"\x81\x8F"
            + "ページ１".encode("cp932")
            + b"\x81\x97"
            + "ページ２".encode("cp932")
        )
        self.assertEqual(stripped, expected)

        packed = strview.pack_queue([(0x00010064, stripped)])
        rec_id, rec_len = struct.unpack_from("<IH", packed, 0)
        self.assertEqual(rec_id, 0x00010064)
        self.assertEqual(rec_len, len(stripped))
        self.assertEqual(packed[6:], stripped)

    def test_le_sjis_convert(self):
        # "エア" in LE-SJIS + 0x8754 padding
        raw = struct.pack("<HHHH", 0x8347, 0x8341, 0x8754, 0x8140)
        out = strview.le_sjis_to_viewer_bytes(raw, cols=16)
        self.assertEqual(out, "エア".encode("cp932"))


if __name__ == "__main__":
    unittest.main()
