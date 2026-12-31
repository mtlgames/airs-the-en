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
        self.assertEqual(len(raw_9b6b0), 3444)
        for row_i in range(41):
            new_row = raw_9b6b0[row_i * 84 : (row_i + 1) * 84]
            old_row = orig_9b6b0[row_i * 84 : (row_i + 1) * 84]
            # Icon byte and leading space preserved; empty rows stay all zero
            self.assertEqual(new_row[:2], old_row[:2], f"calendar row {row_i} prefix changed")
            if not any(old_row):
                self.assertEqual(new_row, old_row, f"empty calendar row {row_i} modified")
            else:
                # Zero leftover Japanese bitmap glyphs (0x04..0x50 hiragana, 0x5D..0xAD katakana)
                for j, b in enumerate(new_row[2:], 2):
                    if (0x04 <= b <= 0x50) or (0x5D <= b <= 0xAD):
                        self.fail(f"calendar row {row_i} +{j} has leftover JP glyph {b:#04x}")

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

    def test_sprite_record_patches(self):
        """Main menu Vibration, calendar W mo., save-slot mo. and race checkpoints have no leftover kana."""
        exe = self.built[disc.EXE]
        for off, text, _, expected_sids, tag in insert.STRIP_SPRITE_TABLES:
            recs = [struct.unpack_from("<3H", exe, off + 6 * i) for i in range(len(expected_sids))]
            self.assertIn(recs[0][1] & 0xFF, (0xF9, 0xFA, 0xB6), f"{tag} missing strip marker")
            self.assertNotIn(recs[1][1] & 0xFF, (0x00, 0xFF), f"{tag} invalid strip id_lo")
            for r in recs[2:]:
                self.assertEqual(r[1], 0xF000, f"{tag} leftover glyph {r[1]:#x}")
        # Calendar header: W + sid 217 (mo.) + cleared 'の'
        self.assertEqual(struct.unpack_from("<2H", exe, 0x9A8F8), (0xF000, 0x1028))
        self.assertEqual(struct.unpack_from("<2H", exe, 0x9A8FC), (0x00D9, 0x1C28))
        self.assertEqual(struct.unpack_from("<2H", exe, 0x9AA98), (0xF000, 0x142A))
        # Save-slot date: narrow strip " mo." in 0x80022E04 / 0x80022E14
        w0 = struct.unpack_from("<I", exe, 0x13604)[0]
        w1 = struct.unpack_from("<I", exe, 0x13614)[0]
        self.assertEqual(w0 >> 8, 0x3402F0)
        self.assertEqual(w1 >> 8, 0x3402F0)
        self.assertIn(w0 & 0xFF, (0xF9, 0xFA, 0xB6))
        # Name Entry defaults to ABC tab (page 2)
        self.assertEqual(struct.unpack_from("<I", exe, 0x34668)[0], 0x90231A2C)
        self.assertEqual(struct.unpack_from("<I", exe, 0x34718)[0], 0x24020002)
        # Sky landing prompt: cleared する/しない UV table + hooked option 2 + widened Dark Shop sid 168
        self.assertEqual(bytes(exe[0x3698:0x36A2]), b"\x00" * 10)
        self.assertEqual(struct.unpack_from("<4H", exe, 0x93F58 + 168 * 8), (0x000F, (44 << 8) | 16, (160 << 8) | 224, 0x7F4B))

    def test_untouched_original_streams_unchanged_with_preset(self):
        """Every untouched original LZSS stream decodes identically with the 1,744 B ring preset."""
        orig_exe, orig_cd = self.orig[disc.EXE], self.orig[disc.CDIMG]
        built_cd = self.built[disc.CDIMG]
        preset_start = 4096 - insert.DICT_SIZE  # 2352

        def stream_safe(data, offset, max_out=262144):
            pos, n = offset, len(data)
            mask, cur, written = 0x80, 0, 0
            while True:
                if mask == 0x80:
                    if pos >= n:
                        return None
                    cur = data[pos]
                    pos += 1
                flag = cur & mask
                mask >>= 1
                if not mask:
                    mask = 0x80
                if flag:
                    for _ in range(8):
                        if mask == 0x80:
                            if pos >= n:
                                return None
                            cur = data[pos]
                            pos += 1
                        mask >>= 1
                        if not mask:
                            mask = 0x80
                    written += 1
                else:
                    ref, v1 = 0, 0x800
                    while v1:
                        if mask == 0x80:
                            if pos >= n:
                                return None
                            cur = data[pos]
                            pos += 1
                        if cur & mask:
                            ref |= v1
                        mask >>= 1
                        if not mask:
                            mask = 0x80
                        v1 >>= 1
                    if ref == 0:
                        return True
                    length, v1 = 0, 0x10
                    while v1:
                        if mask == 0x80:
                            if pos >= n:
                                return None
                            cur = data[pos]
                            pos += 1
                        if cur & mask:
                            length |= v1
                        mask >>= 1
                        if not mask:
                            mask = 0x80
                        v1 >>= 1
                    length += 3
                    if written < 4095:
                        for i in range(length):
                            idx = (ref + i) & 0xFFF
                            if idx >= preset_start and written < idx:
                                return False
                            written += 1
                    else:
                        written += length
                if written > max_out:
                    return None

        checked = 0
        # All untouched op0 VRAM pages, op2 streams, and entry[97]+0 screens in CDIMG
        for index in range(1, 108):
            words = struct.unpack_from("<16I", orig_exe, 0xA676C + 64 * index)
            if not words[0] or words[0] == 0xFFFFFFFF:
                continue
            start = ((words[0] & 0xFFFFF) - disc.CDIMG.lba) * disc.DATA
            end = start + (words[0] >> 20) * disc.DATA
            if start < 0 or end > len(orig_cd) or end <= start:
                continue
            for cmd in words[2::2]:
                if cmd in (0, 0xFFFFFFFF):
                    continue
                op = cmd >> 28
                off = start + ((cmd >> 16) & 0xFFF) * disc.DATA
                if op in (0, 2) and off < end and built_cd[off : off + 32] == orig_cd[off : off + 32]:
                    res = stream_safe(orig_cd, off)
                    self.assertTrue(res, f"CDIMG entry[{index}] op{op} at {off:#x} reads preset region")
                    checked += 1

        s97 = ((struct.unpack_from("<I", orig_exe, 0xA676C + 64 * 97)[0] & 0xFFFFF) - disc.CDIMG.lba) * disc.DATA
        for o in struct.unpack_from("<7I", orig_cd, s97):
            off = s97 + 0x80 + o
            if built_cd[off : off + 32] == orig_cd[off : off + 32]:
                self.assertTrue(stream_safe(orig_cd, off), f"entry[97] sub at {off:#x} reads preset region")
                checked += 1

        self.assertGreaterEqual(checked, 80)


if __name__ == "__main__":
    unittest.main()
