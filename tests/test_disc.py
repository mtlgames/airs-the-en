"""Exercise the same unpack/repack path as the build, without touching build/."""
import filecmp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build
import check_rom
import disc


class TestDisc(unittest.TestCase):
    def test_identity(self):
        check_rom.check()
        files = disc.unpack(build.ROM)
        self.assertEqual(files[disc.EXE][:8], b"PS-X EXE")
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            rebuilt = Path(tmp) / "rebuilt.bin"
            disc.repack(build.ROM, rebuilt, files)
            self.assertTrue(filecmp.cmp(build.ROM, rebuilt, shallow=False),
                            "unpack/repack changed the disc")

    def test_changed_payloads_and_parity(self):
        # A tiny track with one sector per file and guards around them.
        # Substitute another real sector's data. Its EDC/P/Q are an independent
        # oracle because the XA subheaders match and the address is excluded.
        with build.ROM.open("rb") as f:
            f.seek(disc.EXE.lba * disc.RAW)
            first, second = f.read(disc.RAW), f.read(disc.RAW)
        self.assertEqual(first[16:24], second[16:24])
        self.assertNotEqual(first[24:2072], second[24:2072])
        a = disc.Extent("CDIMG.BIN", 1, 1)
        b = disc.Extent("SLPS_019.16", 3, 1)
        guard = bytes(disc.RAW)
        with tempfile.TemporaryDirectory() as tmp, patch.multiple(disc, CDIMG=a, EXE=b):
            src, dst = Path(tmp) / "src", Path(tmp) / "dst"
            src.write_bytes(guard + first + guard + second + guard)
            files = disc.unpack(src)
            files[a], files[b] = files[b], files[a]
            disc.repack(src, dst, files)
            self.assertEqual(dst.read_bytes(), guard + first[:24] + second[24:] +
                             guard + second[:24] + first[24:] + guard)
            files[a].append(0)
            with self.assertRaisesRegex(ValueError, "CDIMG"):
                disc.repack(src, dst, files)

    def test_reject_wrong_sector_format(self):
        for mode, submode in ((1, 0), (2, 0x20)):
            header = disc.SYNC + bytes((0, 2, 0, mode)) + bytes((0, 0, submode, 0)) * 2
            with self.assertRaisesRegex(ValueError, "Form 1"):
                disc.form1(header, bytes(disc.DATA))
