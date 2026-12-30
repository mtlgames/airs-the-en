"""Save editor for The Airs (PS1, SLPS-01916) memory cards (.mcd).

Starts from a real game-written base .mcd (never from zeros), edits fields in the chosen save slot,
recomputes the game's 0x960-byte additive checksum at payload+0x960 and PS1 memory-card directory XORs.

Usage:
    python -X utf8 tools/debug/save.py inspect work/saves/base.mcd
    python -X utf8 tools/debug/save.py edit work/saves/base.mcd work/saves/out.mcd \\
        --town 1 --air 999999 --level 99 --set-flag 0x100 --items 0,1,2,3 --name-player WWWWWW
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

MCD_SIZE = 131072
BLOCK_SIZE = 8192
PAYLOAD_OFF = 0x200
PAYLOAD_LEN = 0x960
CHECKSUM_OFF = PAYLOAD_OFF + PAYLOAD_LEN  # 0xB60

# Custom 1-byte bitmap font table subset (ASCII -> (glyph_idx, le_sjis_u16)) from 0x800C17CC
# Verified from SLPS_019.16: 0x00=space(0x8280), 0xBA..0xD3=A..Z, 0xD4..0xED=a..z, 0xEE..0xF7=0..9
ASCII_TO_FONT: dict[str, tuple[int, int]] = {" ": (0x00, 0x8280)}
for _i in range(26):
    ASCII_TO_FONT[chr(ord("A") + _i)] = (0xBA + _i, 0x8260 + _i)
    ASCII_TO_FONT[chr(ord("a") + _i)] = (0xD4 + _i, 0x8281 + _i)
for _i in range(10):
    ASCII_TO_FONT[chr(ord("0") + _i)] = (0xEE + _i, 0x824F + _i)


def xor_frame(frame: bytearray | bytes) -> int:
    x = 0
    for b in frame[:127]:
        x ^= b
    return x


def fix_mc_directory_xors(mcd: bytearray) -> None:
    """Recompute XOR checksums for block 0 header and all 15 directory frames."""
    for idx in range(16):
        off = idx * 128
        mcd[off + 127] = xor_frame(mcd[off : off + 128])


def find_slots(mcd: bytes | bytearray) -> list[tuple[int, str]]:
    """Return list of (slot_1_to_15, filename) for active Airs saves on this card."""
    out = []
    for slot in range(1, 16):
        off = slot * 128
        state = mcd[off]
        if state == 0x51:
            fname = bytes(mcd[off + 0x0A : off + 0x1E]).split(b"\x00", 1)[0].decode("ascii", errors="replace")
            if fname.startswith("BISLPS-01916"):
                out.append((slot, fname))
    return out


def calc_checksum(block: bytes | bytearray) -> int:
    return sum(block[PAYLOAD_OFF : PAYLOAD_OFF + PAYLOAD_LEN]) & 0xFFFFFFFF


def verify_slot(mcd: bytes | bytearray, slot: int) -> tuple[bool, int, int]:
    base = slot * BLOCK_SIZE
    blk = mcd[base : base + BLOCK_SIZE]
    stored = struct.unpack_from("<I", blk, CHECKSUM_OFF)[0]
    actual = calc_checksum(blk)
    return stored == actual, actual, stored


def encode_name6(text: str) -> tuple[list[int], list[int], bytes]:
    """Encode up to 6 ASCII chars into (6 sprite u16s, 6 LE-SJIS u16s, 12 BE-SJIS bytes)."""
    padded = (text[:6]).ljust(6, " ")
    sprs, le_sjis, be_bytes = [], [], bytearray()
    for ch in padded:
        if ch in ASCII_TO_FONT:
            idx, sj = ASCII_TO_FONT[ch]
        else:
            # Allow fullwidth CP932 characters directly for JP tests
            b = ch.encode("cp932")
            if len(b) != 2:
                raise ValueError(f"Unsupported save name char {ch!r}")
            sj = (b[0] << 8) | b[1]
            idx = 0x00
        sprs.append(0xF000 + idx)
        le_sjis.append(sj)
        be_sj = 0x8140 if sj == 0x8280 else sj
        be_bytes.extend([be_sj >> 8, be_sj & 0xFF])
    return sprs, le_sjis, bytes(be_bytes)


class AirsSave:
    """Editable view of one Airs save slot inside a 128 KB PS1 memory card."""

    def __init__(self, mcd: bytes | bytearray, slot: int | None = None):
        if len(mcd) != MCD_SIZE:
            raise ValueError(f"Expected {MCD_SIZE}-byte .mcd, got {len(mcd)}")
        self.mcd = bytearray(mcd)
        slots = find_slots(self.mcd)
        if slot is None:
            if not slots:
                raise ValueError("No BISLPS-01916 save slot found on memory card")
            slot = slots[0][0]
        self.slot = slot
        self.base = slot * BLOCK_SIZE
        self.p = self.base + PAYLOAD_OFF

    def _u8(self, off: int) -> int:
        return self.mcd[self.p + off]

    def _w8(self, off: int, v: int) -> None:
        self.mcd[self.p + off] = v & 0xFF

    def _u16(self, off: int) -> int:
        return struct.unpack_from("<H", self.mcd, self.p + off)[0]

    def _w16(self, off: int, v: int) -> None:
        struct.pack_into("<H", self.mcd, self.p + off, v & 0xFFFF)

    def _u32(self, off: int) -> int:
        return struct.unpack_from("<I", self.mcd, self.p + off)[0]

    def _w32(self, off: int, v: int) -> None:
        struct.pack_into("<I", self.mcd, self.p + off, v & 0xFFFFFFFF)

    def set_town(self, town_id: int, region_id: int | None = None, loc_id: int | None = None) -> None:
        self._w16(0x3D8, town_id)
        self._w16(0x3DA, town_id if region_id is None else region_id)
        if loc_id is not None:
            self._w16(0x3DC, loc_id)

    def set_air(self, amount: int) -> None:
        self._w32(0x048, max(0, min(999999, amount)))

    def set_fame(self, fame: int) -> None:
        self._w8(0x898, max(0, min(99, fame)))

    def set_clock(self, ticks: int) -> None:
        self._w32(0x000, ticks)

    def set_progress(self, progress: int) -> None:
        self._w16(0x004, progress)

    def set_flag(self, flag_id: int, on: bool = True) -> None:
        if not (0 <= flag_id < 4096):
            raise ValueError(f"flag_id {flag_id} out of 0..4095")
        byte_off = 0x578 + (flag_id >> 3)
        bit = 1 << (flag_id & 7)
        cur = self._u8(byte_off)
        self._w8(byte_off, (cur | bit) if on else (cur & ~bit))

    def get_flag(self, flag_id: int) -> bool:
        byte_off = 0x578 + (flag_id >> 3)
        return bool(self._u8(byte_off) & (1 << (flag_id & 7)))

    def set_inventory(self, items: list[int], clear_rest: bool = True, qty: int = 1) -> None:
        if len(items) > 256:
            raise ValueError("Inventory holds at most 256 items")
        q = max(1, min(99, qty))
        for i, item_id in enumerate(items):
            self._w16(0x0B8 + i * 2, item_id)
            self._w8(0x3E8 + i, q)
        if clear_rest:
            for i in range(len(items), 256):
                self._w16(0x0B8 + i * 2, 0xFFFF)
                self._w8(0x3E8 + i, 0)

    def set_equipped(self, parts: list[int]) -> None:
        for i, p in enumerate(parts[:8]):
            self._w16(0x0A2 + i * 2, p)

    def set_crew_level(self, level: int, stats: int | None = None, exp: int | None = None) -> None:
        for member in range(3):
            self._w8(0x8A0 + member, max(1, min(99, level)))
            if stats is not None:
                for s in range(7):
                    self._w16(0x8A4 + s * 6 + member * 2, stats)
            if exp is not None:
                self._w32(0x8E8 + member * 4, exp)

    def set_name(self, which: int, text: str) -> None:
        """which: 0=player, 1=Airan, 2=Picky, 3=Tapler."""
        if which not in (0, 1, 2, 3):
            raise ValueError("which must be 0..3")
        sprs, le_sjis, be_bytes = encode_name6(text)
        for j in range(6):
            self._w16(0x006 + (which * 6 + j) * 2, sprs[j])
            self._w16(0x064 + (which * 6 + j) * 2, le_sjis[j])
        if which == 0:
            self.mcd[self.base + 0x0E : self.base + 0x1A] = be_bytes

    def unlock_all_news(self) -> None:
        """Set news article flags 0x80..0xFF (128..255, checked at 0x80022344)."""
        for f in range(0x80, 0x100):
            self.set_flag(f, True)

    def unlock_museum(self) -> None:
        """Set museum flags 0xC1C..0xC66 (checked at 0x800358CC)."""
        for f in range(0xC1C, 0xC1C + 0x4B):
            self.set_flag(f, True)

    def unlock_all_god_skills(self) -> None:
        for i in range(0x80):
            self._w8(0x818 + i, 1)

    def finalize(self) -> bytes:
        csum = calc_checksum(self.mcd[self.base : self.base + BLOCK_SIZE])
        struct.pack_into("<I", self.mcd, self.base + CHECKSUM_OFF, csum)
        fix_mc_directory_xors(self.mcd)
        return bytes(self.mcd)

    def summary(self) -> dict[str, object]:
        ok, actual, stored = verify_slot(self.mcd, self.slot)
        inv = [self._u16(0x0B8 + i * 2) for i in range(256)]
        inv_used = [x for x in inv if x != 0xFFFF]
        return {
            "slot": self.slot,
            "checksum_ok": ok,
            "checksum": f"0x{actual:08X} (stored 0x{stored:08X})",
            "town": self._u16(0x3D8),
            "region": self._u16(0x3DA),
            "loc": self._u16(0x3DC),
            "air": self._u32(0x048),
            "fame": self._u8(0x898),
            "clock": self._u32(0x000),
            "progress": self._u16(0x004),
            "levels": [self._u8(0x8A0 + i) for i in range(3)],
            "inventory_count": len(inv_used),
            "equipped": [self._u16(0x0A2 + i * 2) for i in range(8)],
        }


def _int_list(s: str) -> list[int]:
    if not s.strip():
        return []
    out = []
    for part in s.split(","):
        part = part.strip()
        if ".." in part:
            lo, hi = part.split("..", 1)
            out.extend(range(int(lo, 0), int(hi, 0) + 1))
        else:
            out.append(int(part, 0))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Inspect save slots on a .mcd card")
    p_ins.add_argument("mcd")
    p_ins.add_argument("--slot", type=int)

    p_ed = sub.add_parser("edit", help="Edit a base .mcd and write an updated .mcd")
    p_ed.add_argument("base_mcd")
    p_ed.add_argument("out_mcd")
    p_ed.add_argument("--slot", type=int)
    p_ed.add_argument("--town", type=lambda s: int(s, 0))
    p_ed.add_argument("--region", type=lambda s: int(s, 0))
    p_ed.add_argument("--loc", type=lambda s: int(s, 0))
    p_ed.add_argument("--air", type=int)
    p_ed.add_argument("--fame", type=int)
    p_ed.add_argument("--clock", type=lambda s: int(s, 0))
    p_ed.add_argument("--progress", type=int)
    p_ed.add_argument("--level", type=int)
    p_ed.add_argument("--stats", type=int)
    p_ed.add_argument("--exp", type=int)
    p_ed.add_argument("--items", help="Comma list or lo..hi ranges of item IDs (0..231)")
    p_ed.add_argument("--item-qty", type=int, default=1, help="Quantity per inventory item (1..99)")
    p_ed.add_argument("--equipped", help="Comma list of up to 8 equipped part IDs")
    p_ed.add_argument("--set-flag", action="append", default=[], help="Event flag ID (dec/hex) to set ON")
    p_ed.add_argument("--clear-flag", action="append", default=[], help="Event flag ID (dec/hex) to set OFF")
    p_ed.add_argument("--name-player")
    p_ed.add_argument("--name-airan")
    p_ed.add_argument("--name-picky")
    p_ed.add_argument("--name-tapler")
    p_ed.add_argument("--all-news", action="store_true")
    p_ed.add_argument("--all-skills", action="store_true")
    p_ed.add_argument("--museum", action="store_true")

    a = ap.parse_args(argv)
    if a.cmd == "inspect":
        data = Path(a.mcd).read_bytes()
        slots = find_slots(data)
        if not slots:
            print("No BISLPS-01916 saves found.")
            return 1
        for sl, fn in slots:
            if a.slot and sl != a.slot:
                continue
            sv = AirsSave(data, sl)
            print(f"Slot {sl} ({fn}): {sv.summary()}")
        return 0

    data = Path(a.base_mcd).read_bytes()
    sv = AirsSave(data, a.slot)
    if a.town is not None:
        sv.set_town(a.town, a.region, a.loc)
    if a.air is not None:
        sv.set_air(a.air)
    if a.fame is not None:
        sv.set_fame(a.fame)
    if a.clock is not None:
        sv.set_clock(a.clock)
    if a.progress is not None:
        sv.set_progress(a.progress)
    if a.level is not None:
        sv.set_crew_level(a.level, a.stats, a.exp)
    if a.items is not None:
        sv.set_inventory(_int_list(a.items), qty=a.item_qty)
    if a.equipped is not None:
        sv.set_equipped(_int_list(a.equipped))
    for f in a.set_flag:
        sv.set_flag(int(f, 0), True)
    for f in a.clear_flag:
        sv.set_flag(int(f, 0), False)
    if a.name_player is not None:
        sv.set_name(0, a.name_player)
    if a.name_airan is not None:
        sv.set_name(1, a.name_airan)
    if a.name_picky is not None:
        sv.set_name(2, a.name_picky)
    if a.name_tapler is not None:
        sv.set_name(3, a.name_tapler)
    if a.all_news:
        sv.unlock_all_news()
    if a.all_skills:
        sv.unlock_all_god_skills()
    if a.museum:
        sv.unlock_museum()

    out = sv.finalize()
    Path(a.out_mcd).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out_mcd).write_bytes(out)
    print(f"Wrote {a.out_mcd}: {AirsSave(out, sv.slot).summary()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
