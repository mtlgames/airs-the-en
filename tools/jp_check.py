"""Leftover-Japanese gate for built build/airs_en.bin (called by tools/release.py).

Checks:
1. SLPS_019.16 via $SKILL/scripts/jp_left.py --sjis --known docs/jp_kept.txt
2. All 5 byte-swapped LE-SJIS text tables (town_descs, title_load, save_msgs, item_descs, news)
   via $SKILL/scripts/jp_left.py --sjis --kanji-runs --min 2
3. PS1 memory-card title (card_title) has zero kana/kanji
4. All 2,532 decompressed dialogue scripts have zero kana/kanji words (2-byte aligned)
5. All bitmap text tables (including calendar_events; excluding Name Entry Hiragana/Katakana grids per D14)
   have zero kana glyph bytes (0x04..0x50, 0x5D..0xAD)
"""
from __future__ import annotations

import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import corpus
import disc
import insert
import lzss
from skill import SCRIPTS
from textcodec import swap_words

JP_RE = re.compile(r"[\u3041-\u3096\u30a1-\u30fa\u3400-\u9fff\u3005]")


def decode_lui_addiu(exe: bytes, ptr_off: int) -> int:
    w0, w1 = struct.unpack_from("<2I", exe, ptr_off)
    hi, lo = w0 & 0xFFFF, w1 & 0xFFFF
    if lo >= 0x8000:
        lo -= 0x10000
    return ((hi << 16) + lo) - 0x8000F800


def run_jp_left(path: Path, *extra: str) -> tuple[int, str]:
    cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "jp_left.py"), str(path), *extra]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def main(argv: list[str] | None = None) -> int:
    built = Path(argv[0]) if argv else ROOT / "build/airs_en.bin"
    if not built.is_file():
        sys.exit(f"jp_check: missing {built}")
    files = disc.unpack(built)
    exe, cd = bytes(files[disc.EXE]), bytes(files[disc.CDIMG])
    part1 = (ROOT / "build/dict_part1.bin").read_bytes()
    part2 = exe[insert.DICT_OFF : insert.DICT_OFF + insert.DICT2_SIZE]
    preset = part1 + part2

    problems: list[str] = []

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        # 1. Raw SLPS_019.16 scan
        exe_p = td / "SLPS_019.16"
        exe_p.write_bytes(exe)
        rc, out = run_jp_left(exe_p, "--sjis", "--known", str(ROOT / "docs/jp_kept.txt"))
        if rc:
            problems.append(f"SLPS_019.16 jp_left.py failed:\n{out}")

        # 2. Decompressed/raw LE-SJIS tables (byte-swapped to BE-SJIS) with --kanji-runs --min 2
        raw_save, _ = lzss.decompress(exe, 0x9B424, preset=preset)
        raw_item, _ = lzss.decompress(exe, decode_lui_addiu(exe, insert.PTR_ITEM_DESCS[0]), preset=preset)
        e1_word = struct.unpack_from("<I", exe, 0xA676C + 64)[0]
        e1_off = ((e1_word & 0xFFFFF) - disc.CDIMG.lba) * disc.DATA
        raw_news, _ = lzss.decompress(cd, e1_off + 83 * disc.DATA, preset=preset)
        le_tables = {
            "town_descs": swap_words(exe[0x9E510:0x9EEF0]),
            "title_load": swap_words(exe[0xA8868:0xA8B80]),
            "save_msgs": swap_words(raw_save),
            "item_descs": swap_words(raw_item),
            "news": swap_words(raw_news),
        }
        for name, data in le_tables.items():
            p = td / f"{name}.bin"
            p.write_bytes(data)
            rc, out = run_jp_left(p, "--sjis", "--kanji-runs", "--min", "2")
            if rc:
                problems.append(f"{name} jp_left.py failed:\n{out}")

    # 3. BE-SJIS card_title
    card_txt = exe[0xA94E0:0xA9520].decode("cp932", errors="replace")
    if JP_RE.search(card_txt):
        problems.append(f"card_title still contains Japanese: {card_txt!r}")

    # 4. All 2,532 decompressed dialogue scripts (2-byte aligned)
    by_name = {disc.EXE.name: exe, disc.CDIMG.name: cd}
    docs = corpus.load()
    checked_scripts = 0
    for path, doc in docs:
        if doc["encoding"] != "dialogue":
            continue
        data = by_name[doc["file"]]
        base = doc["scripts"][0]["offset"]
        for sc in doc["scripts"]:
            rel = struct.unpack_from("<I", data, sc["ptr"])[0]
            raw, _ = lzss.decompress(data, base + rel, max_out=10240, preset=preset)
            checked_scripts += 1
            for i in range(0, len(raw), 2):
                w = (raw[i] << 8) | raw[i + 1]
                if 0x20 <= raw[i] <= 0x7E and 0x20 <= raw[i + 1] <= 0x7E:
                    continue
                if 0x829F <= w <= 0x8396 or w >= 0x889F:
                    problems.append(f"{path.stem} script {sc['number']} +{i:#x}: leftover JP word {w:#06x}")
                    break

    # 5. Compressed calendar_events + all fixed bitmap tables (excluding Name Entry Hiragana/Katakana keyboard grids)
    raw_cal, _ = lzss.decompress(exe, decode_lui_addiu(exe, insert.PTR_9B6B0[0]), preset=preset)
    for row_i in range(41):
        row = raw_cal[row_i * 84 : (row_i + 1) * 84]
        for j, b in enumerate(row[2:], 2):
            if (0x04 <= b <= 0x50) or (0x5D <= b <= 0xAD):
                problems.append(f"calendar_events row {row_i} +{j}: leftover JP bitmap glyph {b:#04x}")
                break

    checked_bm = 0
    for path, doc in docs:
        if doc["encoding"] != "bitmap" or path.stem in ("calendar_events", "defaults"):
            continue
        data = by_name[doc["file"]]
        base = doc["offset"]
        for e in doc["entries"]:
            if e["status"] == "data":
                continue
            checked_bm += 1
            sl = data[base + e["offset"] : base + e["offset"] + e["max"]]
            # Strip tokens [marker, id_lo] use 0xF9/0xFA/0xB6 followed by arbitrary id_lo (1..254): skip token pairs!
            i = 0
            while i < len(sl):
                b = sl[i]
                if b in (0xF9, 0xFA, 0xB6) and i + 1 < len(sl):
                    i += 2
                    continue
                if (0x04 <= b <= 0x50) or (0x5D <= b <= 0xAD):
                    problems.append(f"{path.stem} {e['id']} +{i}: leftover JP bitmap glyph {b:#04x}")
                    break
                i += 1

    if problems:
        for p in problems[:30]:
            print("FAIL", p)
        return 1
    print(f"jp_check ok: SLPS_019.16, 5 LE-SJIS tables, card_title, {checked_scripts} scripts, calendar_events, {checked_bm} bitmap entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
