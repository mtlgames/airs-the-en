"""Insert the full English script, fixed tables, narrow strips, redrawn textures, widened cutouts and engine hooks.

    python -X utf8 tools/insert.py    dry-run size report of every bank, compressed table and narrow strip payload"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import os
import struct
import subprocess
from pathlib import Path

from PIL import Image

import batches
from check_rom import ROOT
import corpus
import disc
import fit
import form
import gfx
import latin
import lzss
import markers
import names
import strips
from textcodec import swap_words

BUILD = ROOT / "build"

# Tight dialogue banks get higher weight when building the 1,744-byte LZSS dictionary preset:
#   352 B in EXE cave 1 (embedded via engine_exe.asm -> ring[2352..2703])
#  1392 B at 0x800AD378..0x800AD8E7 (end of repacked EXE LZSS block -> ring[2704..4095])
DICT1_SIZE = 352
DICT2_SIZE = 1200
DICT_SIZE = DICT1_SIZE + DICT2_SIZE  # 1552 B
DICT_RAM = 0x800AD438
DICT_OFF = DICT_RAM - 0x8000F800     # 0x9DC38 in SLPS_019.16
PACKED_BLOCK_START = 0x9B424         # save_msgs + 0x9B6B0 + item_descs + garage + DICT2
PACKED_BLOCK_END = 0x9E0E8           # 11,460 B total (DICT2 sits at 0x9DB78..0x9E0E7)
TIGHT_WEIGHTS = {"town05": 6, "town06": 5, "town07": 2, "town00": 2, "town15": 2, "sky2": 2, "sky5": 2}

# Single-xref lui/addiu $a0 pointer sites for the 3 moved blocks inside 0x9B424..0x9DB97
PTR_9B6B0 = (0x12C9C, 0x800AAEB0)
PTR_ITEM_DESCS = (0x14634, 0x800AB32C)
PTR_GARAGE = (0x12900, 0x800AC378)

# 5 widened graphics sprite descriptors in 0x800A3758 (file 0x93F58), stride 8: (id, old_4H, new_4H)
WIDENED_SPRITES = (
    # 168 (0x0A8): Dark Shop (townmenu 160,32 -> tp 0x0F u=160,v=224 44x16 single-line)
    (168, (0x000F, (40 << 8) | 16, (80 << 8) | 224, 0x7F4B),
          (0x000F, (44 << 8) | 16, (160 << 8) | 224, 0x7F4B)),
    # 244 (0x0F4): Hardness (status 216,128 39x16, tp 0x0D; 216+39=255 avoids 8-bit u wrap)
    (244, (0x000E, (31 << 8) | 16, (64 << 8) | 0, 0x7F4B),
          (0x000D, (39 << 8) | 16, (216 << 8) | 128, 0x7F4B)),
    # 252 (0x0FC): Luck (status 480,16 -> tp 0x0E u=224,v=16 24x16)
    (252, (0x000E, (16 << 8) | 16, (96 << 8) | 0, 0x7F4B),
          (0x000E, (24 << 8) | 16, (224 << 8) | 16, 0x7F4B)),
    # 360 (0x168): Count (replaces garage Qty; status 208,160 28x16, tp 0x0D)
    (360, (0x000C, (16 << 8) | 16, (200 << 8) | 208, 0x7F4B),
          (0x000D, (28 << 8) | 16, (208 << 8) | 160, 0x7F4B)),
    # 625 (0x271): Checkpoints (race 192,184 52x16, tp 0x17)
    (625, (0x0017, (48 << 8) | 16, (192 << 8) | 184, 0x7F4B),
          (0x0017, (52 << 8) | 16, (192 << 8) | 184, 0x7F4B)),
)

# 6-byte (flags, 0xF0xx sid, (x<<8)|y) EXE sprite-record strings replaced with narrow strips:
# (file_offset, text, x_delta_for_left_align, expected_8_sids, tag)
STRIP_SPRITE_TABLES = (
    # Main menu "バイブレーション" above R1 R2 / ON OFF (0x800ADCA8, flags=0x0490 left-aligned -> x+2 compensates -4px)
    (0x9E4A8, "Vibration", 2, (0xF08D, 0xF060, 0xF093, 0xF0A9, 0xF053, 0xF074, 0xF0A4, 0xF0AD), "table:menu_vibration"),
    # Race results checkpoint town names (0x800A9738..0x800A995F, flags=0x0044 centered)
    (0x99F38, "South Island", 0, (0xF072, 0xF062, 0xF076, 0xF05E, 0xF060, 0xF0A6, 0xF0AD, 0xF086), "table:race_cp1"),
    (0x99FB6, "Biara", 0, (0xF090, 0xF05E, 0xF0A6, 0xF000, 0xF000, 0xF000, 0xF000, 0xF000), "table:race_cp2"),
    (0x9A034, "Yapunya", 0, (0xF0A1, 0xF094, 0xF0AD, 0xF0A1, 0xF000, 0xF000, 0xF000, 0xF000), "table:race_cp3"),
    (0x9A0B2, "Roppand", 0, (0xF0AA, 0xF080, 0xF08E, 0xF0AD, 0xF086, 0xF000, 0xF000, 0xF000), "table:race_cp4"),
    (0x9A130, "Welcand", 0, (0xF062, 0xF064, 0xF0A8, 0xF068, 0xF0AD, 0xF086, 0xF000, 0xF000), "table:race_cp5"),
)

# Calendar left-panel header (0x800AA0F8/0x800AA0FC/0x800AA298): replace WのM with W mo. (sid 217 = 0x00D9)
CALENDAR_HEADER_PATCHES = (
    (0x9A8F8, (0xF000, 0x0F28), (0xF000, 0x1028), "layout:calendar_month"),
    (0x9A8FC, (0xF0FB, 0x1828), (0x00D9, 0x1C28), "layout:calendar_mo"),
    (0x9AA98, (0x801E, 0x142A), (0xF000, 0x142A), "layout:calendar_clear_no"),
)

# Occupied save-slot date (0x80022E04/0x80022E14): ori $v0, $zero, 0xF02E ('の') / 0xF0FB ('月') -> narrow strip " mo."
SAVE_SLOT_DATE_SITES = (
    (0x13604, 0x3402F02E, "code:save_date_no"),
    (0x13614, 0x3402F0FB, "code:save_date_mo"),
)

# Name Entry starts on the ABC tab (page 2) instead of Hiragana (page 1):
# 0x80043E68: lbu $v1, 0x19B4($at) -> 0x1A2C($at); 0x80043F18: addiu $v0, $zero, 1 -> 2
NAME_ENTRY_ABC_PATCHES = (
    (0x34668, 0x902319B4, 0x90231A2C, "code:name_entry_abc_grid"),
    (0x34718, 0x24020001, 0x24020002, "code:name_entry_abc_tab"),
)

# Exact byte spans modified by engine_exe.asm (for write verification)
ENGINE_EXE_SPANS = (
    (0x15A64 - 0xF800, 8, "hook:boot_unpack"),
    (0x15E40 - 0xF800, 8, "hook:lzss_init"),
    (0x183E4 - 0xF800, 8, "hook:sprite_f000"),
    (0x18584 - 0xF800, 16, "hook:sprite_shift"),
    (0x23BB0 - 0xF800, 8, "hook:cal_char"),
    (0x30F3C - 0xF800, 8, "hook:moveimage_npc"),
    (0x31054 - 0xF800, 8, "hook:moveimage_cat"),
    (0x31760 - 0xF800, 8, "hook:moveimage_teams1"),
    (0x31908 - 0xF800, 8, "hook:moveimage_teams2"),
    (0x34B2C - 0xF800, 8, "hook:fmv_reset"),
    (0x5331C - 0xF800, 8, "hook:land_opt2"),
    (0xA3588 - 0xF800, 464, "code:engine_exe"),
    (0xBB800 - 0xF800, 196, "code:boot_unpack"),
)

# Expected original bytes at every hook site (revision guard)
EXPECTED_HOOKS = {
    0x15A64 - 0xF800: bytes.fromhex("dacf000c00400624"),
    0x15E40 - 0xF800: bytes.fromhex("00f0bd2701000c24"),
    0x183E4 - 0xF800: bytes.fromhex("85106334ff0f4432"),
    0x18584 - 0xF800: bytes.fromhex("00048230020040100002823021a8a702"),
    0x23BB0 - 0xF800: bytes.fromhex("0100842421104700"),
    0x30F3C - 0xF800: bytes.fromhex("0000249285106334"),
    0x31054 - 0xF800: bytes.fromhex("0000249285106334"),
    0x31760 - 0xF800: bytes.fromhex("2110a20310004490"),
    0x31908 - 0xF800: bytes.fromhex("2110a20310004490"),
    0x34B2C - 0xF800: bytes.fromhex("c859000ce0010724"),
    0x5331C - 0xF800: bytes.fromhex("30000a2446000224"),
}


class WriteLog:
    """Track every byte written to SLPS_019.16 and CDIMG.BIN for romdiff.py --writes."""

    def __init__(self, orig_files: dict) -> None:
        self.orig = {f.name: bytes(data) for f, data in orig_files.items()}
        self.entries: dict[str, list[str]] = {f.name: [] for f in orig_files}

    def put(self, target_name: str, buf: bytearray, off: int, data: bytes, by: str) -> None:
        orig_slice = self.orig[target_name][off : off + len(data)]
        if len(orig_slice) != len(data):
            raise ValueError(f"{target_name} write out of range at {off:#x} ({len(data)} B)")
        self.entries[target_name].append(f"{off:X} {orig_slice.hex()} {data.hex()} {by}")
        buf[off : off + len(data)] = data

    def record_diff(self, target_name: str, before: bytes, after: bytearray, spans: list[tuple[int, int, str]]) -> None:
        """Verify only the declared spans changed between before and after, and log each changed span."""
        check = bytearray(after)
        for off, size, by in spans:
            if after[off : off + size] != before[off : off + size]:
                self.entries[target_name].append(
                    f"{off:X} {self.orig[target_name][off : off + size].hex()} {bytes(after[off : off + size]).hex()} {by}"
                )
            check[off : off + size] = before[off : off + size]
        if bytes(check) != before:
            first = next(i for i in range(len(before)) if check[i] != before[i])
            raise ValueError(f"{target_name}: unexpected write outside declared spans at {first:#x}")

    def save(self, folder: Path = BUILD) -> None:
        folder.mkdir(exist_ok=True)
        for name, lines in self.entries.items():
            tag = "exe" if name == disc.EXE.name else "cdimg"
            (folder / f"writes_{tag}.txt").write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8", newline="\n")


def _drawn_dialogue(entry: dict, en: str, speaker_names: dict) -> str:
    """Format a dialogue/choice/museum entry into its exact as-drawn lines (\\n-joined) for boxes.py."""
    w = fit.Writer()
    row = entry | {"jp": entry["_src"]["jp"]} if "_src" in entry else entry
    fit.entry(w, row, en, speaker_names, entry["box"] != "museum")
    lines_out: list[str] = []
    cur: list[str] = []
    col = 0
    for tok in w.out:
        if tok in ("[n]", "[page]"):
            lines_out.append("".join(cur))
            cur, col = [], 0
        elif tok.startswith("[name:"):
            if col >= fit.COLS:
                lines_out.append("".join(cur))
                cur, col = [], 0
            cur.append("WW")
            col += 2
        elif tok in fit.VALUE_COLS:
            n = fit.VALUE_COLS[tok]
            if col + n > fit.COLS and cur:
                lines_out.append("".join(cur))
                cur, col = [], 0
            cur.append("W" * n)
            col += n
        elif tok.startswith("["):
            continue
        else:
            # Paired ASCII (2 cells) or single fullwidth char (2 cells)
            if col >= fit.COLS:
                lines_out.append("".join(cur))
                cur, col = [], 0
            cur.append(tok)
            col += 2
    if cur or not lines_out:
        lines_out.append("".join(cur))
    return "\\n".join(lines_out).replace("\t", " ")


def export_text_and_strings(docs, folder: Path = BUILD, speaker_names: dict | None = None) -> None:
    """Write build/text.tsv (id, group, jp, en as drawn) and build/strings.tsv (id, hex_id) for boxes.py & textcover.py."""
    folder.mkdir(exist_ok=True)
    if speaker_names is None:
        speaker_names = form.speakers()
    text_lines = ["id\tgroup\tjp\ten\n"]
    str_lines = ["# id\thex_id\n"]
    idx = 0
    for _, doc in docs:
        enc = doc["encoding"]
        for e in doc["entries"]:
            if not corpus.translatable(e):
                continue
            idx += 1
            box = e["box"]
            jp_raw = e["jp"].replace("\t", " ").replace("\n", "\\n")
            en_raw = corpus.english(e)
            if enc == "dialogue":
                jp_out = jp_raw
                en_out = _drawn_dialogue(e, en_raw, speaker_names)
            elif box == "card_title":
                jp_out = jp_raw
                en_out = encode_card_title().decode("cp932")
            elif box in batches.ROWS:
                jp_out = ("".join(c if c.isascii() else "W" for c in e["jp"]) if enc == "bitmap" else jp_raw)
                en_out = "\\n".join(batches.wrapped(e, en_raw)).replace("\t", " ")
            elif enc == "bitmap":
                jp_clean = e["jp"].removesuffix("[F8]").removeprefix("←").rstrip()
                jp_out = "".join(c if c.isascii() else "W" for c in jp_clean)
                en_out = en_raw.replace("\t", " ").replace("\n", "\\n")
            else:
                jp_out = jp_raw
                en_out = en_raw.replace("\t", " ").replace("\n", "\\n")
            text_lines.append(f"{e['id']}\t{box}\t{jp_out}\t{en_out}\n")
            str_lines.append(f"{e['id']}\t{idx:08X}\n")
    (folder / "text.tsv").write_text("".join(text_lines), encoding="utf-8", newline="\n")
    (folder / "strings.tsv").write_text("".join(str_lines), encoding="utf-8", newline="\n")


def mips_lui_addiu_a0(addr: int) -> bytes:
    lo = addr & 0xFFFF
    hi = (addr >> 16) + (1 if lo >= 0x8000 else 0)
    return struct.pack("<2I", 0x3C040000 | (hi & 0xFFFF), 0x24840000 | lo)


def _pack_with_preset(args: tuple[bytes, bytes]) -> bytes:
    body, preset = args
    stream = lzss.compress_dp(body, preset=preset)
    if lzss.decompress(stream, preset=preset) != (body, len(stream)):
        raise ValueError("failed LZSS roundtrip with preset")
    return stream


def dialogue_bank(doc, speaker_names, codec, english_map):
    """[(script, raw_body, entry_count)] for one dialogue bank."""
    rows = {e["id"]: e | {"jp": e["_src"]["jp"]} for e in doc["entries"]}
    scripts = []
    for script in doc["scripts"]:
        parts = [rows[p] for p in script["layout"] if p in rows]
        tokens = fit.script(script["layout"], rows, lambda e: english_map[e["id"]], speaker_names)
        body = fit.encode(tokens, codec)
        if len(body) > 10240:
            raise ValueError(f"{script['number']}: {len(body)} bytes, the script buffer holds 10240")
        scripts.append((script, body, len(parts)))
    return scripts


def build_dialogue_banks(docs, speaker_names, codec):
    english_map = {}
    raw_banks = []
    for path, doc in docs:
        if doc["encoding"] == "dialogue":
            english_map.update((e["id"], corpus.english(e)) for e in doc["entries"])
            raw_banks.append((path.stem, doc, dialogue_bank(doc, speaker_names, codec, english_map)))
    weighted = [
        (body, TIGHT_WEIGHTS.get(name, 1))
        for name, _, scripts in raw_banks
        for _, body, _ in scripts
    ]
    preset = lzss.build_dict(weighted, size=DICT_SIZE)
    all_bodies = [(body, preset) for _, _, scripts in raw_banks for _, body, _ in scripts]
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        streams = iter(pool.map(_pack_with_preset, all_bodies, chunksize=24))
        packed = [
            (name, doc, [(script, body, next(streams)) for script, body, _ in scripts])
            for name, doc, scripts in raw_banks
        ]
    return preset, packed


def encode_le_block(doc, orig_raw: bytes, codec) -> tuple[bytes, int]:
    """Encode all non-data entries of an LE-SJIS fixed table. Returns (raw_bytes, written_count)."""
    raw = bytearray(orig_raw)
    written = 0
    for e in doc["entries"]:
        if e["status"] == "data":
            continue
        box = e["box"]
        if not corpus.translatable(e) and not e.get("en"):
            # Unused numeric town_descs keep their original LE-SJIS bytes
            continue
        en = corpus.english(e)
        cols, nrows = batches.ROWS[box]
        lines = batches.wrapped(e, en)
        if len(lines) > nrows or any(len(line) > cols for line in lines):
            raise ValueError(f"{e['id']} ({box}) overflows {cols}x{nrows}: {lines}")
        padded = "".join(line.ljust(cols) for line in lines).ljust(e["max"])
        if len(padded) != e["max"]:
            raise ValueError(f"{e['id']}: padded len {len(padded)} != {e['max']}")
        raw[e["offset"] : e["offset"] + e["max"]] = swap_words(latin.pairs(padded))
        written += 1
    return bytes(raw), written


def encode_name_entry_legend() -> bytes:
    """37 6-byte (0x80xx sid, x<<4, y<<4) records at EXE 0xB24A8 (RAM 0x800C1CA8) for the Name Entry legend."""
    # 0x8000 8x8 font in status.png (31 glyphs/row): A..Z = 0x7C..0x95, ':' = 0x7A, ○=0xA4, △=0xA5, □=0xA6, ×=0xA7
    sym = {"○": 0xA4, "△": 0xA5, "□": 0xA6, "×": 0xA7, ":": 0x7A}
    rows = [
        (132, [(44, "○"), *zip(range(54, 102, 8), "SELECT")]),
        (148, [(44, "×"), *zip(range(54, 102, 8), "DELETE")]),
        (164, [(44, "△"), *zip(range(54, 110, 8), "DEFAULT")]),
        (180, [(44, "□"), *zip(range(54, 102, 8), "RANDOM")]),
        (196, list(zip(range(42, 106, 8), "START:OK"))),
    ]
    out = bytearray()
    for y, items in rows:
        for x, ch in items:
            code = sym[ch] if ch in sym else 0x7C + ord(ch) - 65
            out.extend(struct.pack("<3H", 0x8000 | code, x << 4, y << 4))
    if len(out) != 37 * 6:
        raise ValueError(f"name_entry_legend is {len(out)} B, expected {37 * 6}")
    return bytes(out)


def encode_card_title() -> bytes:
    """64-byte external PS1 memory-card title preserving all runtime-filled dynamic fields."""
    text = "AIRS ??????Slot00 1/00 am00:00C0"
    wide = "".join(chr(ord(c) + 0xFEE0) if c != " " else "　" for c in text)
    raw = wide.encode("cp932")
    if len(raw) != 64:
        raise ValueError(f"card_title is {len(raw)} bytes, expected 64")
    return raw


def _render_garage_bytes(files: dict) -> bytes:
    """Read redrawn gfx/out/garage.png into raw 4bpp bytes matching the original garage texture."""
    tex = next(t for t in gfx.textures(files) if t.name == "garage")
    data = bytearray(gfx.raw(files, tex))
    pixels = Image.open(gfx.OUT / "garage.png").tobytes()
    pixels = bytes(a | b << 4 for a, b in zip(pixels[::2], pixels[1::2]))
    data[: len(pixels)] = pixels
    return bytes(data)


def install_engine_exe(exe: bytearray, log: WriteLog) -> None:
    """Assemble tools/asm/engine_exe.asm onto exe, verifying expected hook bytes and exact changed spans."""
    for off, expected in EXPECTED_HOOKS.items():
        if bytes(exe[off : off + len(expected)]) != expected:
            raise ValueError(f"unexpected original opcode at {off + 0x8000F800:#010x}")
    before = bytes(exe)
    temp = BUILD / "engine.exe"
    temp.write_bytes(before)
    subprocess.run(
        [ROOT / "tools/armips/armips.exe", "tools/asm/engine_exe.asm", "-erroronwarning"],
        cwd=ROOT, check=True,
    )
    exe[:] = temp.read_bytes()
    log.record_diff(disc.EXE.name, before, exe, list(ENGINE_EXE_SPANS))


def install(files: dict, write_logs: bool = True) -> dict:
    """Install the complete English translation into unpacked {EXE, CDIMG} buffers."""
    BUILD.mkdir(exist_ok=True)
    log = WriteLog(files)
    exe, cd = files[disc.EXE], files[disc.CDIMG]
    by_name = {f.name: data for f, data in files.items()}
    speaker_names, codec = form.speakers(), markers.load_codec()
    docs = corpus.load(speaker_names)

    # 1. Install paired-letter BIOS font hook (pairs.asm) and default names (names.asm + defaults.json)
    before_font = bytes(exe)
    markers.install_font(exe)
    log.record_diff(disc.EXE.name, before_font, exe, [
        (0x1AF34 - 0xF800, 4, "hook:pairs_lookup"),
        (0x38470 - 0xF800, 0x50, "hook:card_date"),
        (0xBB054 - 0xF800, 0xBB700 - 0xBB054, "code:pairs_font"),
    ])

    before_names = bytes(exe)
    names.install(exe)
    # Record exact spans touched by names.install (pair glyph words, defaults table, names.asm hooks)
    names_spans = [
        (names.GLYPH_WORDS + 2 * glyph, 2, f"names:glyph_{pair}")
        for pair, glyph in names.PAIRS.items()
    ] + [
        (0x979FC, 24, "table:defaults"),
        (names.PATCHED[0][0], names.PATCHED[0][1], "hook:craft_name"),
        (names.PATCHED[1][0], names.PATCHED[1][1], "code:craft_name"),
    ]
    log.record_diff(disc.EXE.name, before_names, exe, names_spans)

    # 2. Build LZSS preset dictionary and compress + install all 25 dialogue banks
    preset, packed_dialogue = build_dialogue_banks(docs, speaker_names, codec)
    dialogue_summary = {}
    for name, doc, scripts in packed_dialogue:
        target_name = doc["file"]
        data = by_name[target_name]
        start = doc["scripts"][0]["offset"]
        limit = doc["limit"]
        payload = bytearray()
        ptrs = bytearray()
        first_ptr = scripts[0][0]["ptr"]
        for i, (script, _, stream) in enumerate(scripts):
            if script["ptr"] != first_ptr + i * 4:
                raise ValueError(f"{name}: non-contiguous pointer table at script {script['number']}")
            ptrs.extend(struct.pack("<I", len(payload)))
            payload.extend(stream)
        if len(payload) > limit - start:
            raise ValueError(f"{name} needs {len(payload)} B, only {limit - start} B available")
        log.put(target_name, data, first_ptr, bytes(ptrs), f"ptrs:{name}")
        log.put(target_name, data, start, bytes(payload).ljust(limit - start, b"\x00"), f"dialogue:{name}")
        dialogue_summary[name] = (len(payload), limit - start)

    # 3. Install LE-SJIS tables + repacked EXE LZSS block (save_msgs, 0x9B6B0, item_descs, garage, DICT)
    by_stem = {p.stem: d for p, d in docs}

    # Uncompressed LE tables: town_descs, title_load
    for stem in ("town_descs", "title_load"):
        doc = by_stem[stem]
        off, size = doc["offset"], doc["size"]
        raw, written = encode_le_block(doc, log.orig[doc["file"]][off : off + size], codec)
        expected_w = sum(1 for e in doc["entries"] if e["status"] != "data" and (corpus.translatable(e) or e.get("en")))
        assert written == expected_w, (stem, written, expected_w)
        log.put(doc["file"], by_name[doc["file"]], off, raw, f"table:{stem}")

    # BE card_title and Name Entry 8x8 legend
    card_doc = by_stem["card_title"]
    log.put(card_doc["file"], by_name[card_doc["file"]], card_doc["offset"], encode_card_title(), "table:card_title")
    log.put(disc.EXE.name, exe, 0xB24A8, encode_name_entry_legend(), "table:name_entry_legend")

    # Compressed CDIMG news (entry[1]+83, 8 sectors = 16,384 B room)
    news_doc = by_stem["news"]
    news_off = news_doc["offset"]
    orig_news_raw, _ = lzss.decompress(log.orig[disc.CDIMG.name], news_off)
    new_news_raw, news_written = encode_le_block(news_doc, orig_news_raw, codec)
    assert news_written == sum(1 for e in news_doc["entries"] if e["status"] != "data")
    news_packed = _pack_with_preset((new_news_raw, preset))
    e1_word = struct.unpack_from("<I", log.orig[disc.EXE.name], 0xA676C + 64)[0]
    e1_off = ((e1_word & 0xFFFFF) - disc.CDIMG.lba) * disc.DATA
    news_room = e1_off + (e1_word >> 20) * disc.DATA - news_off
    if len(news_packed) > news_room:
        raise ValueError(f"news needs {len(news_packed)} B, room {news_room} B")
    log.put(disc.CDIMG.name, cd, news_off, news_packed.ljust(news_room, b"\x00"), "table:news")

    # Contiguous EXE LZSS block 0x9B424..0x9E0E8: save_msgs + calendar_events + item_descs + garage + DICT
    save_doc, cal_doc, item_doc = by_stem["save_msgs"], by_stem["calendar_events"], by_stem["item_descs"]
    orig_save_raw, _ = lzss.decompress(log.orig[disc.EXE.name], save_doc["offset"])
    new_save_raw, save_w = encode_le_block(save_doc, orig_save_raw, codec)
    assert save_w == sum(1 for e in save_doc["entries"] if e["status"] != "data")
    save_packed = _pack_with_preset((new_save_raw, preset))

    orig_cal_raw, _ = lzss.decompress(log.orig[disc.EXE.name], cal_doc["offset"])
    new_cal_raw = bytearray(orig_cal_raw)
    cal_w = 0
    for e in cal_doc["entries"]:
        if e["status"] == "data":
            continue
        new_cal_raw[e["offset"] : e["offset"] + e["max"]] = strips.encode_calendar(e)
        cal_w += 1
    assert cal_w == sum(1 for e in cal_doc["entries"] if e["status"] != "data")
    for d_off, d_len in cal_doc["data"]:
        assert new_cal_raw[d_off : d_off + d_len] == orig_cal_raw[d_off : d_off + d_len]
    cal_packed = _pack_with_preset((bytes(new_cal_raw), preset))

    orig_item_raw, _ = lzss.decompress(log.orig[disc.EXE.name], item_doc["offset"])
    new_item_raw, item_w = encode_le_block(item_doc, orig_item_raw, codec)
    assert item_w == sum(1 for e in item_doc["entries"] if e["status"] != "data")
    item_packed = _pack_with_preset((new_item_raw, preset))

    garage_raw = _render_garage_bytes(files)
    garage_packed = _pack_with_preset((garage_raw, preset))

    # Pack sequentially with 4-byte alignment
    def align4(x: int) -> int:
        return (x + 3) & ~3

    block = bytearray(PACKED_BLOCK_END - PACKED_BLOCK_START)
    cur = 0
    block[cur : cur + len(save_packed)] = save_packed
    cur = align4(cur + len(save_packed))

    off_9b6b0 = PACKED_BLOCK_START + cur
    block[cur : cur + len(cal_packed)] = cal_packed
    cur = align4(cur + len(cal_packed))

    off_item = PACKED_BLOCK_START + cur
    block[cur : cur + len(item_packed)] = item_packed
    cur = align4(cur + len(item_packed))

    off_garage = PACKED_BLOCK_START + cur
    block[cur : cur + len(garage_packed)] = garage_packed
    cur = align4(cur + len(garage_packed))

    if PACKED_BLOCK_START + cur > DICT_OFF:
        raise ValueError(
            f"repacked EXE LZSS block ends at {PACKED_BLOCK_START + cur:#x}, colliding with DICT2 at {DICT_OFF:#x}"
        )
    (BUILD / "dict_part1.bin").write_bytes(preset[:DICT1_SIZE])
    block[DICT_OFF - PACKED_BLOCK_START : DICT_OFF - PACKED_BLOCK_START + DICT2_SIZE] = preset[DICT1_SIZE:]
    log.put(disc.EXE.name, exe, PACKED_BLOCK_START, bytes(block), "packed:save_item_garage_dict")

    # Update the 3 single-xref lui/addiu $a0 pointers (asserting exact original instructions!)
    for (ptr_off, old_ram), new_off, tag in (
        (PTR_9B6B0, off_9b6b0, "ptr:9b6b0"),
        (PTR_ITEM_DESCS, off_item, "ptr:item_descs"),
        (PTR_GARAGE, off_garage, "ptr:garage"),
    ):
        expected_old = mips_lui_addiu_a0(old_ram)
        if bytes(exe[ptr_off : ptr_off + 8]) != expected_old:
            raise ValueError(f"{tag}: unexpected original lui/addiu at {ptr_off:#x}")
        log.put(disc.EXE.name, exe, ptr_off, mips_lui_addiu_a0(new_off + 0x8000F800), tag)

    # 4. Install all bitmap fixed tables via StripTable (excluding defaults and compressed calendar_events)
    strip_table = strips.StripTable()
    bitmap_counts = {}
    for path, doc in docs:
        if doc["encoding"] != "bitmap" or path.stem in ("defaults", "calendar_events"):
            continue
        off, size = doc["offset"], doc["size"]
        raw = bytearray(log.orig[doc["file"]][off : off + size])
        written = 0
        for e in doc["entries"]:
            if e["status"] == "data":
                continue
            enc = strip_table.encode_entry(e)
            if len(enc) != e["max"]:
                raise ValueError(f"{e['id']}: encoded {len(enc)} != max {e['max']}")
            raw[e["offset"] : e["offset"] + e["max"]] = enc
            written += 1
        expected_w = sum(1 for e in doc["entries"] if e["status"] != "data")
        assert written == expected_w, (path.stem, written, expected_w)
        # Verify preserved data spans are unchanged
        for d_off, d_len in doc["data"]:
            assert raw[d_off : d_off + d_len] == log.orig[doc["file"]][off + d_off : off + d_off + d_len]
        log.put(doc["file"], by_name[doc["file"]], off, bytes(raw), f"table:{path.stem}")
        bitmap_counts[path.stem] = written

    # 4b. Patch EXE 6-byte sprite-record strings (main menu Vibration + race results checkpoints) via narrow strips
    for off, text, dx, expected_sids, tag in STRIP_SPRITE_TABLES:
        recs = [struct.unpack_from("<3H", exe, off + 6 * i) for i in range(len(expected_sids))]
        if tuple(r[1] for r in recs) != expected_sids:
            raise ValueError(f"{tag}: unexpected original sprite IDs at {off:#x}")
        marker, id_lo = strip_table.intern(text)
        new_recs = bytearray()
        for i, (fl, _, xy) in enumerate(recs):
            if i == 0:
                x, y = (xy >> 8) + dx, xy & 0xFF
                new_recs.extend(struct.pack("<3H", fl, 0xF000 | marker, (x << 8) | y))
            elif i == 1:
                new_recs.extend(struct.pack("<3H", fl, 0xF000 | id_lo, xy))
            else:
                new_recs.extend(struct.pack("<3H", fl, 0xF000, xy))
        log.put(disc.EXE.name, exe, off, bytes(new_recs), tag)

    # 4c. Patch calendar header (WのM -> W mo., matching bottom panel) and occupied save-slot date (WのM -> W mo.)
    for off, old_pair, new_pair, tag in CALENDAR_HEADER_PATCHES:
        if bytes(exe[off : off + 4]) != struct.pack("<2H", *old_pair):
            raise ValueError(f"{tag}: unexpected original calendar layout at {off:#x}")
        log.put(disc.EXE.name, exe, off, struct.pack("<2H", *new_pair), tag)

    mo_tok = strip_table.intern(" mo.")
    for (off, expected_word, tag), byte_val in zip(SAVE_SLOT_DATE_SITES, mo_tok):
        if struct.unpack_from("<I", exe, off)[0] != expected_word:
            raise ValueError(f"{tag}: unexpected original instruction at {off:#x}")
        log.put(disc.EXE.name, exe, off, struct.pack("<I", 0x3402F000 | byte_val), tag)

    # 4d. Default Name Entry to the ABC tab (page 2) instead of Hiragana (page 1)
    for off, expected_word, new_word, tag in NAME_ENTRY_ABC_PATCHES:
        if struct.unpack_from("<I", exe, off)[0] != expected_word:
            raise ValueError(f"{tag}: unexpected original instruction at {off:#x}")
        log.put(disc.EXE.name, exe, off, struct.pack("<I", new_word), tag)

    # 4e. Clear the 5 hardcoded (u, v) Japanese suffix tiles ("する"/"しない") for the Sky landing prompt (0x80012E98)
    land_uv_off = 0x3698
    if bytes(exe[land_uv_off : land_uv_off + 10]) != bytes.fromhex("c8006820b80058101800"):
        raise ValueError("land_prompt_clear: unexpected original UV table at 0x3698")
    log.put(disc.EXE.name, exe, land_uv_off, b"\x00" * 10, "table:land_prompt_clear")

    # 5. Install all 27 other redrawn textures into CDIMG (garage installed in step 3; status DP-packed below)
    before_cd_gfx = bytes(cd)
    gfx_names = [t.name for t in gfx.textures(files) if t.name not in ("garage", "status")]
    gfx.install(files, gfx_names)
    # Log exact deduplicated texture spans in CDIMG
    gfx_spans = []
    seen_cd_offsets = set()
    for t in gfx.textures(files):
        if t.name in ("garage", "status"):
            continue
        for f, offset in t.places:
            if f != disc.CDIMG or offset in seen_cd_offsets:
                continue
            seen_cd_offsets.add(offset)
            end = offset + (lzss.decompress(log.orig[disc.CDIMG.name], offset)[1] if t.packed else len(gfx.raw(files, t)))
            limit = end
            while limit % disc.DATA and not log.orig[disc.CDIMG.name][limit]:
                limit += 1
            gfx_spans.append((offset, limit - offset, f"gfx:{t.name}"))
    log.record_diff(disc.CDIMG.name, before_cd_gfx, cd, gfx_spans)

    # DP-compress status texture into entry[1]+57..+0x20E00 (17,920 B room, disjoint from engine_ram at +0x20E00)
    status_tex = next(t for t in gfx.textures(files) if t.name == "status")
    status_raw = bytearray(gfx.raw(files, status_tex))
    status_px = Image.open(gfx.OUT / "status.png").tobytes()
    status_px = bytes(a | b << 4 for a, b in zip(status_px[::2], status_px[1::2]))
    status_raw[: len(status_px)] = status_px
    status_packed = lzss.compress_dp(bytes(status_raw))
    if lzss.decompress(status_packed, preset=preset) != (bytes(status_raw), len(status_packed)):
        raise ValueError("status texture failed LZSS roundtrip")
    status_off = e1_off + 57 * disc.DATA
    status_room = 0x20E00 - 57 * disc.DATA
    if len(status_packed) > status_room:
        raise ValueError(f"status texture ({len(status_packed)} B) exceeds {status_room} B before engine_ram")
    log.put(disc.CDIMG.name, cd, status_off, status_packed.ljust(status_room, b"\x00"), "gfx:status")

    # 6. Patch the 4 widened sprite cutouts in 0x800A3758 (asserting original 8 bytes!)
    for sid, old_vals, new_vals in WIDENED_SPRITES:
        sp_off = 0x93F58 + sid * 8
        expected = struct.pack("<4H", *old_vals)
        if bytes(exe[sp_off : sp_off + 8]) != expected:
            raise ValueError(f"sprite {sid}: unexpected original descriptor at {sp_off:#x}")
        log.put(disc.EXE.name, exe, sp_off, struct.pack("<4H", *new_vals), f"sprite:{sid}")

    # 7. Build engine_ram.bin and place compressed at CDIMG entry[1]+0x20E00..+69*2048 (6,656 B)
    ram_img = strip_table.build_ram_image()
    before_cd_ram = bytes(cd)
    ram_cd_off, ram_packed_len = strips.install_ram_payload(files, ram_img, preset=preset)
    log.record_diff(disc.CDIMG.name, before_cd_ram, cd, [(ram_cd_off, 0x1A00, "code:engine_ram")])

    # 8. Assemble and install engine_exe.asm hooks
    install_engine_exe(exe, log)

    if write_logs:
        log.save(BUILD)
        export_text_and_strings(docs, BUILD)

    return {
        "dialogue": dialogue_summary,
        "news": (len(news_packed), news_room),
        "save_msgs": len(save_packed),
        "calendar_events": len(cal_packed),
        "item_descs": len(item_packed),
        "garage": len(garage_packed),
        "dict_spare": DICT_OFF - (PACKED_BLOCK_START + cur),
        "strips": (len(strip_table.strings), len(ram_img), ram_packed_len),
        "bitmap_tables": bitmap_counts,
    }


def report() -> int:
    import build
    files = disc.unpack(build.ROM)
    info = install(files, write_logs=True)
    for name, (sz, room) in sorted(info["dialogue"].items()):
        print(f"  {name:8} {sz:7} / {room:7} ({sz * 100 // room:3}%)")
    print(f"  news     {info['news'][0]:7} / {info['news'][1]:7} ({info['news'][0] * 100 // info['news'][1]:3}%)")
    print(f"  EXE packed: save={info['save_msgs']} cal={info['calendar_events']} item={info['item_descs']} garage={info['garage']} "
          f"dict={DICT_SIZE} spare={info['dict_spare']} B")
    n_str, raw_ram, pack_ram = info["strips"]
    print(f"  strips: {n_str} unique strings, engine_ram={raw_ram}/9984 B raw, {pack_ram}/6656 B packed")
    return 0


if __name__ == "__main__":
    raise SystemExit(report())
