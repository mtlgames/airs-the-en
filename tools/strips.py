"""Narrow proportional bitmap-text strip engine builder (docs/re/font.md).

Collects all menu/battle/NPC/team/category strings that use narrow proportional strips, assigns 2-byte
`[marker, id_lo]` tokens (markers 0xF9, 0xFA, 0xB6; id_lo in 1..254), generates the resident RAM payload
(`build/engine_ram.bin`, unpacked at boot to 0x801D1000..0x801D36FF), and encodes every bitmap table entry.
"""
from __future__ import annotations

import struct
import subprocess
from pathlib import Path

from check_rom import ROOT
import corpus
import disc
import lzss
import narrow
import pixelfont

BUILD = ROOT / "build"

# 3 unused bitmap glyph bytes -> up to 3 * 254 = 762 unique narrow strings.
# Never 0x00 (space) or 0xFF (battle terminator); never 0x5A ('.'), 0xF8 (tab arrow), or 0xFB..0xFF (date glyphs).
MARKERS = (0xF9, 0xFA, 0xB6)

# 16 verified 100%-free 80x16 4bpp VRAM slots (tpage, u, v, vram_x, vram_y)
VRAM_SLOTS = (
    # tpage 0x07 (x=448..511, y=240..255)
    (0x07,   0, 240, 448, 240),
    (0x07,  80, 240, 468, 240),
    (0x07, 160, 240, 488, 240),
    # tpage 0x09 (x=576..639, y=240..255)
    (0x09,   0, 240, 576, 240),
    (0x09,  80, 240, 596, 240),
    (0x09, 160, 240, 616, 240),
    # tpage 0x0A (x=640..703, y=240..255)
    (0x0A,   0, 240, 640, 240),
    (0x0A,  80, 240, 660, 240),
    (0x0A, 160, 240, 680, 240),
    # tpage 0x1F (x=992..1023, u=128..207, v=0..63 & 208..255)
    (0x1F, 128,   0, 992, 256),
    (0x1F, 128,  16, 992, 272),
    (0x1F, 128,  32, 992, 288),
    (0x1F, 128,  48, 992, 304),
    (0x1F, 128, 208, 992, 464),
    (0x1F, 128, 224, 992, 480),
    (0x1F, 128, 240, 992, 496),
)

# Normal 1-byte glyph map for fixed bitmap boxes that stay on the native 8x16 bitmap font.
GLYPH_MARKS = {
    " ": 0x00, "-": 0x53, "~": 0x54, "!": 0x55, "?": 0x56,
    ":": 0x59, ".": 0x5A, "/": 0x5B, "<": 0xB1, ">": 0xB2,
    "(": 0xB3, ")": 0xB4, "←": 0xB9,
}

# Extra punctuation mapped by cal_char_hook (0x80023BB0 -> status.png 0xF133..0xF135)
CAL_MARKS = {",": 0x01, "'": 0x02, '"': 0x03}

# Boxes rendered with narrow proportional strips
STRIP_BOXES = {
    "item_names", "tune", "menu_skills", "battle_skills", "attacks",
    "categories", "npc", "characters", "teams", "models", "retire",
    "tabs_left", "tabs_right", "rewards", "level_up",
}

FF_BOXES = {"rewards", "inventory_full", "level_up", "battle_skills"}


def encode_plain(text: str, max_len: int, ff_term: bool = False, extra: dict[str, int] | None = None) -> bytes:
    """Encode ASCII into the game's native 1-byte bitmap glyph indices (0x00..0xF7)."""
    out = bytearray()
    for c in text:
        if extra and c in extra:
            out.append(extra[c])
        elif c in GLYPH_MARKS:
            out.append(GLYPH_MARKS[c])
        elif "A" <= c <= "Z":
            out.append(0xBA + ord(c) - 65)
        elif "a" <= c <= "z":
            out.append(0xD4 + ord(c) - 97)
        elif "0" <= c <= "9":
            out.append(0xEE + ord(c) - 48)
        else:
            raise ValueError(f"no native bitmap glyph for {c!r} in {text!r}")
    if len(out) > max_len:
        raise ValueError(f"{text!r} is {len(out)} bytes, max {max_len}")
    if ff_term and len(out) < max_len:
        out.append(0xFF)
    return bytes(out).ljust(max_len, b"\x00")


def encode_calendar(entry: dict) -> bytes:
    """Encode a calendar_events entry (26x3 native bitmap lines + 2-space indents) into 82 bytes."""
    import batches
    en = corpus.english(entry)
    lines = batches.wrapped(entry, en)
    if len(lines) > 3 or any(len(line) > 26 for line in lines):
        raise ValueError(f"{entry['id']} overflows 26x3: {lines}")
    while len(lines) < 3:
        lines.append("")
    rows = [encode_plain(line, 26, extra=CAL_MARKS) for line in lines]
    out = rows[0] + b"\x00\x00" + rows[1] + b"\x00\x00" + rows[2]
    if len(out) != 82:
        raise ValueError(f"{entry['id']}: encoded calendar row is {len(out)} B, expected 82")
    return out


class StripTable:
    """Deduplicated narrow-strip string pool with [marker, id_lo] encoding."""

    def __init__(self) -> None:
        self.strings: list[str] = []
        self.by_text: dict[str, int] = {}

    def intern(self, text: str) -> bytes:
        if any(not 32 <= ord(c) <= 126 for c in text):
            raise ValueError(f"non-ASCII strip string {text!r}")
        if text not in self.by_text:
            # Skip id_lo == 0 and id_lo == 255 (avoid NUL/space and 0xFF battle terminator!)
            idx = len(self.strings)
            page, rem = divmod(idx, 254)
            if page >= len(MARKERS):
                raise ValueError(f"too many unique narrow strings ({idx + 1} > {len(MARKERS) * 254})")
            self.by_text[text] = (page << 8) | (rem + 1)
            self.strings.append(text)
        code = self.by_text[text]
        page, id_lo = code >> 8, code & 0xFF
        return bytes((MARKERS[page], id_lo))

    def encode_entry(self, entry: dict) -> bytes:
        box, max_len = entry["box"], entry["max"]
        en = corpus.english(entry)
        ff = box in FF_BOXES

        # Native 1-byte boxes (plus the 1-byte ':' separator in rewards, and exact-fit LEVEL / UP !! in level_up)
        if box not in STRIP_BOXES or max_len < 2 or (box == "level_up" and len(en) <= max_len):
            return encode_plain(en, max_len, ff_term=ff)

        # Keyboard tabs preserve their hardware arrow sprites at byte 0 (←) and byte 9 (0xF8).
        # tabs_left sits at x136 (arrow x136..143, text x144..207 before tabs_right at x208 = 64 px clear).
        if box == "tabs_left":
            inner = en.removeprefix("←")
            if pixelfont.width(inner) > max_len * 8:
                raise ValueError(f"tabs_left too wide ({pixelfont.width(inner)}px): {en!r}")
            tok = self.intern(inner)
            return (b"\xB9" + tok).ljust(max_len, b"\x00")

        if box == "tabs_right":
            inner = en.removesuffix("[F8]").strip()
            w = pixelfont.width(inner)
            if w > (max_len - 1) * 8:
                raise ValueError(f"tabs_right too wide ({w}px): {en!r}")
            tok = self.intern(inner)
            # Right-align the narrow strip immediately before the blinking 0xF8 arrow at byte max_len - 1
            pad = max(0, (max_len - 1) - (w + 7) // 8)
            return (b"\x00" * pad + tok).ljust(max_len - 1, b"\x00") + b"\xF8"

        # Check pixel width against box limit (narrow.CELLS or max_len * 8)
        lim = narrow.limit(box) if box in narrow.CELLS else max_len * 8
        # rewards/level_up have extra visual padding after short JP labels; enforce <= 80 px (max strip width)
        if box in ("rewards", "level_up"):
            lim = 80
        w = pixelfont.width(en)
        if w > lim:
            raise ValueError(f"{entry['id']} ({box}) is {w}px > {lim}px: {en!r}")

        tok = self.intern(en)
        if ff:
            # Put 0xFF right after the 2-byte marker+id_lo so FF-terminated loops stop cleanly after 2 slots
            return (tok + b"\xFF").ljust(max_len, b"\x00")[:max_len]
        return tok.ljust(max_len, b"\x00")

    def build_ram_image(self) -> bytes:
        """Build build/engine_ram.bin via armips (unpacked at boot to 0x801D1000..0x801D36FF)."""
        BUILD.mkdir(exist_ok=True)
        # 1. 16-slot VRAM table
        slots_bin = b"".join(
            struct.pack("<4H", tp, (u << 8) | v, vx, vy) for tp, u, v, vx, vy in VRAM_SLOTS
        )
        (BUILD / "strips_slots.bin").write_bytes(slots_bin)

        # 2. 94-char font table (chars 33..126, 12 bytes each: ink_w + 11 MSB-aligned 'normal' rows)
        font_bin = bytearray()
        for code in range(33, 127):
            c = chr(code)
            if c in pixelfont.GLYPHS:
                ink, rows = pixelfont.GLYPHS[c]
                font_bin.append(ink)
                shift = 8 - ink
                for r_idx in pixelfont.SIZES["normal"]:
                    font_bin.append((rows[r_idx] << shift) & 0xFF)
            else:
                font_bin.extend(b"\x04" + bytes(11))
        assert len(font_bin) == 94 * 12
        (BUILD / "strips_font.bin").write_bytes(bytes(font_bin))

        # 3. Direct-indexed offset table keyed by str_id = (page << 8) | id_lo (up to max_code + 1)
        max_code = max(self.by_text.values(), default=0)
        offs = [0] * (max_code + 1)
        pool = bytearray()
        for text, code in sorted(self.by_text.items(), key=lambda kv: kv[1]):
            offs[code] = len(pool)
            pool.extend(text.encode("ascii") + b"\x00")
        if len(pool) >= 65536:
            raise ValueError(f"strip string pool too large ({len(pool)} B)")
        offs_bin = struct.pack(f"<{len(offs)}H", *offs)
        (BUILD / "strips_offs.bin").write_bytes(offs_bin)
        (BUILD / "strips_pool.bin").write_bytes(bytes(pool))

        # 4. Assemble tools/asm/engine_ram.asm with armips -erroronwarning
        subprocess.run(
            [ROOT / "tools/armips/armips.exe", "tools/asm/engine_ram.asm", "-erroronwarning"],
            cwd=ROOT, check=True,
        )
        ram_img = (BUILD / "engine_ram.bin").read_bytes()
        if len(ram_img) > 0x2700:
            raise ValueError(f"engine_ram.bin is {len(ram_img)} B, limit {0x2700} B")
        return ram_img


def install_ram_payload(files: dict, ram_img: bytes, preset: bytes = b"") -> tuple[int, int]:
    """Compress engine_ram.bin and place it at CDIMG entry[1]+0x20E00 (RAM 0x80198E00 during boot).

    Must be called AFTER gfx.install(files) so we can assert it never overlaps redrawn `status` at +57.
    Returns (cd_offset, packed_len).
    """
    exe, cd = files[disc.EXE], files[disc.CDIMG]
    e1_word = struct.unpack_from("<I", exe, 0xA676C + 64)[0]
    e1_off = ((e1_word & 0xFFFFF) - disc.CDIMG.lba) * disc.DATA
    status_off = e1_off + 57 * disc.DATA
    _, status_len = lzss.decompress(cd, status_off, preset=preset)
    target_off = e1_off + 0x20E00
    end_off = e1_off + 69 * disc.DATA  # townmenu starts at +69
    if status_off + status_len > target_off:
        raise ValueError(f"status texture ({status_len} B) overlaps engine_ram slot ({target_off - status_off} B available)")
    packed = lzss.compress_dp(ram_img, preset=preset)
    if lzss.decompress(packed, preset=preset) != (ram_img, len(packed)):
        raise ValueError("engine_ram.bin failed LZSS roundtrip")
    if len(packed) > end_off - target_off:
        raise ValueError(f"packed engine_ram.bin ({len(packed)} B) exceeds slot ({end_off - target_off} B)")
    cd[target_off:end_off] = packed.ljust(end_off - target_off, b"\x00")
    return target_off, len(packed)
