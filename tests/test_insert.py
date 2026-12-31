"""Phase 7 build-level checks: romdiff --writes, hook branch safety, pointer/LZSS integrity, zero leftover JP."""
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build
import check_rom
import corpus
import disc
import insert
import lzss
import names
from skill import SKILL

JAPANESE = re.compile(r"[\u3041-\u3096\u30a1-\u30fa\u3400-\u9fff\u3005]")


class TestInsert(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        check_rom.check()
        cls.orig = disc.unpack(build.ROM)
        cls.built = {f: bytearray(d) for f, d in cls.orig.items()}
        cls.tmp = tempfile.TemporaryDirectory(dir=ROOT)
        cls.tmpdir = Path(cls.tmp.name)
        cls.info = insert.install(cls.built, write_logs=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_romdiff_writes_exact(self):
        """Every changed byte in SLPS_019.16 and CDIMG.BIN is accounted for in build/writes_*.txt with no overlaps."""
        romdiff = Path(SKILL) / "scripts/romdiff.py"
        for extent, tag in ((disc.EXE, "exe"), (disc.CDIMG, "cdimg")):
            orig_p = self.tmpdir / f"orig_{tag}.bin"
            new_p = self.tmpdir / f"new_{tag}.bin"
            orig_p.write_bytes(self.orig[extent])
            new_p.write_bytes(self.built[extent])
            writes = insert.BUILD / f"writes_{tag}.txt"
            res = subprocess.run(
                [sys.executable, "-X", "utf8", str(romdiff), str(orig_p), str(new_p), "--writes", str(writes)],
                cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(res.returncode, 0, f"romdiff failed on {extent.name}:\n{res.stdout}\n{res.stderr}")

    def test_hook_spans_swallow_no_branch_targets(self):
        """No j/jal/branch within +-4 KB lands strictly inside any overwritten EXE hook span."""
        exe = self.orig[disc.EXE]
        spans = [
            (0x8001AF34, 4),   # pairs.asm
            (0x80038470, 0x50),  # pairs.asm card date
            (0x80043D2C, 0x28),  # names.asm craft name
        ] + [
            (off + 0x8000F800, size)
            for off, size, tag in insert.ENGINE_EXE_SPANS
            if tag.startswith("hook:")
        ]
        for addr, size in spans:
            lo, hi = addr, addr + size
            scan_lo = max(0x800, (addr - 0x8000F800) - 4096)
            scan_hi = min(0x95000, (addr - 0x8000F800) + 4096)
            for off in range(scan_lo, scan_hi, 4):
                pc = off + 0x8000F800
                if lo <= pc < hi:
                    continue
                w = struct.unpack_from("<I", exe, off)[0]
                op = w >> 26
                target = None
                if op in (2, 3):
                    target = (pc & 0xF0000000) | ((w & 0x3FFFFFF) << 2)
                elif op in (1, 4, 5, 6, 7):
                    imm = w & 0xFFFF
                    if imm >= 0x8000:
                        imm -= 0x10000
                    target = pc + 4 + (imm << 2)
                if target is not None:
                    self.assertFalse(lo < target < hi, f"branch at {pc:#x} lands inside hook {lo:#x}..{hi:#x}")

    def _read_preset(self):
        exe = self.built[disc.EXE]
        part1 = (insert.BUILD / "dict_part1.bin").read_bytes()
        # Verify dict_part1 is actually embedded inside Cave 1 of the built EXE!
        cave1 = bytes(exe[0x93D88:0x93F58])
        self.assertIn(part1, cave1)
        part2 = bytes(exe[insert.DICT_OFF : insert.DICT_OFF + insert.DICT2_SIZE])
        return part1 + part2

    def test_repointed_lzss_blocks_and_preset_decompress(self):
        """All 4 EXE LZSS blocks, CDIMG news, and entry[1]+66 engine_ram decompress cleanly with the EXE preset."""
        exe = self.built[disc.EXE]
        cd = self.built[disc.CDIMG]
        preset = self._read_preset()
        self.assertEqual(len(preset), insert.DICT_SIZE)

        def decode_lui_addiu(ptr_off):
            w0, w1 = struct.unpack_from("<2I", exe, ptr_off)
            hi = w0 & 0xFFFF
            lo = w1 & 0xFFFF
            if lo >= 0x8000:
                lo -= 0x10000
            return ((hi << 16) + lo) - 0x8000F800

        # save_msgs (fixed at 0x9B424), 0x9B6B0, item_descs, garage
        raw_save, _ = lzss.decompress(exe, 0x9B424, preset=preset)
        self.assertEqual(len(raw_save), 2376)

        off_9b6b0 = decode_lui_addiu(insert.PTR_9B6B0[0])
        raw_9b6b0, _ = lzss.decompress(exe, off_9b6b0, preset=preset)
        orig_9b6b0, _ = lzss.decompress(self.orig[disc.EXE], 0x9B6B0)
        self.assertEqual(raw_9b6b0, orig_9b6b0)

        off_item = decode_lui_addiu(insert.PTR_ITEM_DESCS[0])
        raw_item, _ = lzss.decompress(exe, off_item, preset=preset)
        self.assertEqual(len(raw_item), 16240)

        off_garage = decode_lui_addiu(insert.PTR_GARAGE[0])
        raw_garage, _ = lzss.decompress(exe, off_garage, preset=preset)
        self.assertEqual(len(raw_garage), 256 * 136 // 2)

        # CDIMG news and engine_ram
        e1_word = struct.unpack_from("<I", exe, 0xA676C + 64)[0]
        e1_off = ((e1_word & 0xFFFFF) - disc.CDIMG.lba) * disc.DATA
        raw_news, _ = lzss.decompress(cd, e1_off + 83 * disc.DATA, preset=preset)
        self.assertEqual(len(raw_news), 25620)
        raw_ram, _ = lzss.decompress(cd, e1_off + 0x20E00, preset=preset)
        self.assertEqual(raw_ram, (insert.BUILD / "engine_ram.bin").read_bytes())

    def test_dialogue_banks_and_zero_leftover_japanese(self):
        """Every repacked dialogue script decompresses <= 10,240 B and holds no leftover kana/kanji."""
        exe, cd = self.built[disc.EXE], self.built[disc.CDIMG]
        preset = self._read_preset()
        by_name = {disc.EXE.name: exe, disc.CDIMG.name: cd}
        checked_scripts = 0
        for path, doc in corpus.load():
            if doc["encoding"] != "dialogue":
                continue
            data = by_name[doc["file"]]
            base = doc["scripts"][0]["offset"]
            for sc in doc["scripts"]:
                rel = struct.unpack_from("<I", data, sc["ptr"])[0]
                raw, _ = lzss.decompress(data, base + rel, max_out=10240, preset=preset)
                self.assertLessEqual(len(raw), 10240)
                checked_scripts += 1
                # Walk 2-byte words: any non-command non-ASCII word must be one of the allowed symbols (　♥♪)
                for i in range(0, len(raw), 2):
                    w = (raw[i] << 8) | raw[i + 1]
                    if 0x20 <= raw[i] <= 0x7E and 0x20 <= raw[i + 1] <= 0x7E:
                        continue
                    if w in (0x8140, 0x8187, 0x81F4):  # space, heart, note
                        continue
                    # Otherwise it must be a control code or fullwidth control argument (0x824F..0x8279, 0x817C, 0x818F)
                    # Note: control arguments are ASCII-encoded as fullwidth SJIS digits/letters; verify no kana/kanji!
                    if 0x829F <= w <= 0x8396 or w >= 0x889F:
                        self.fail(f"{path.stem} script {sc['number']} at +{i:#x} has leftover JP word {w:#06x}")
        self.assertEqual(checked_scripts, 2532)


if __name__ == "__main__":
    unittest.main()
