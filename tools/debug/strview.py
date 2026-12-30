"""Build string-viewer binary queues for tools/debug/strview.lua and optionally run them in PCSX-Redux.

Supports:
  - Dialogue scripts from resident EXE (0..99) or any of the 24 CDIMG.BIN containers (town00..15, sky0..6, museum),
    stripped of conditional/scene-changing opcodes so EVERY text line renders through the game's own dialogue box!
  - Fixed-width LE-SJIS tables (town_descs, title_load, save_msgs, item_descs, news_titles, news_articles),
    converted to BE-SJIS with explicit ￥ line wraps for in-box inspection.
  - Custom Shift-JIS / ASCII test strings (--text "...").

Usage:
    python -X utf8 tools/debug/strview.py build-queue --out work/qa/strview/queue.bin \\
        --scripts town00:100,101,102 --tables town_descs:0..5 item_descs:0..3
    python -X utf8 tools/debug/strview.py run --rom build/airs_en.cue --out work/qa/strview \\
        --scripts town00:100,101 --tables town_descs:0..2 --sheet
"""
from __future__ import annotations

import argparse
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import lzss  # noqa: E402

EXE_BASE = 0x8000F800
CDIMG_LBA = 265044

# Control code lengths in BE-SJIS dialogue scripts (from docs/re/text.md, verified across all 2,532 scripts)
CTRL_LEN: dict[int, int] = {
    0x814F: 10,  # ＾ portrait (keep safe? strip or keep)
    0x8159: 10,  # 〆 event/camera
    0x815E: 10,  # ／ chain script
    0x8162: 6,   # ｜ engine cmd
    0x818F: 2,   # ￥ newline
    0x8191: 4,   # ￠ screen/movie
    0x8194: 4,   # ＃ text color
    0x8197: 2,   # ＠ page wait + clear
    0x8199: 2,   # ☆ button wait
    0x819A: 4,   # ★ name char
    0x819B: 6,   # ○ typing delay
    0x819C: 4,   # ● mode byte
    0x819E: 6,   # ◎ subcmd
    0x819F: 10,  # ◆ SFX/BGM
    0x81A0: 10,  # □ give/remove item
    0x81A6: 10,  # ※ shop/battle
    0x81A7: 4,   # 〒 voice/blip
    0x83BF: 6,   # α label
    0x83C0: 6,   # β goto
    0x83C1: 4,   # γ choice
    0x83C2: 2,   # δ cond load
    0x83C3: 2,   # ε end
    0x83C6: 2,   # θ cond load
    0x83CA: 2,   # μ advance clock
    0x83CE: 2,   # π begin choice
    0x8754: 2,   # Ⅰ reset cond / blank
    0x8755: 10,  # Ⅱ check flag
    0x8756: 20,  # Ⅲ check time
    0x8757: 14,  # Ⅳ check money
    0x8758: 10,  # Ⅴ set flag on
    0x8759: 10,  # Ⅵ set flag off
    0x875A: 10,  # Ⅶ fame
    0x875B: 14,  # Ⅷ money
    0x875C: 10,  # Ⅸ day
    0x875D: 10,  # Ⅹ check item
}

# Codes safe to keep when previewing dialogue text inside the string viewer (no side effects or jumps)
KEEP_CODES = {
    0x818F,  # ￥ newline
    0x8194,  # ＃ color
    0x8197,  # ＠ page wait + clear
    0x819A,  # ★ name token
}

CONTAINER_MAP: dict[str, tuple[int, int]] = {}


def _exe_u32(exe: bytes, ram: int) -> int:
    return struct.unpack_from("<I", exe, ram - EXE_BASE)[0]


def _entry_sec(exe: bytes, entry_idx: int) -> tuple[int, int]:
    w0 = _exe_u32(exe, 0x800B5F6C + entry_idx * 64)
    return (w0 & 0xFFFFF) - CDIMG_LBA, (w0 >> 20) & 0xFFF


def load_script_raw(exe: bytes, cdimg: bytes, container: str, script_id: int) -> bytes:
    """Decompress raw BE-SJIS script bytes from EXE resident or a CDIMG container."""
    if container == "res":
        if not (0 <= script_id < 100):
            raise ValueError(f"res script_id must be 0..99, got {script_id}")
        off = _exe_u32(exe, 0x800A864C + script_id * 4)
        dec, _ = lzss.decompress(exe, (0x800A7B14 + off) - EXE_BASE)
        return dec

    if container.startswith("town"):
        t = int(container[4:])
        entry = 3 + t * 2
        rel = _exe_u32(exe, 0x800103A4 + t * 4)
    elif container.startswith("sky"):
        s = int(container[3:])
        entry = 35 + s * 2
        rel = 81 * 2048
    elif container == "museum":
        entry = 97
        rel = 70 * 2048
    else:
        raise ValueError(f"Unknown container {container!r}")

    if script_id < 100:
        raise ValueError(f"{container} script_id must be >= 100, got {script_id}")
    sec, _ = _entry_sec(exe, entry)
    base = sec * 2048 + rel
    off = struct.unpack_from("<I", cdimg, base + (script_id - 100) * 4)[0]
    dec, _ = lzss.decompress(cdimg, base + 0x800 + off)
    return dec


def strip_script_for_viewer(raw: bytes, max_pages: int | None = None) -> bytes:
    """Strip control/jump/scene-changing ops, keeping text, newlines, colors, name tokens, and page breaks."""
    out = bytearray()
    i = 0
    n = len(raw)
    has_text = False
    pages = 0
    while i + 1 < n:
        code = (raw[i] << 8) | raw[i + 1]
        clen = CTRL_LEN.get(code)
        if clen is not None:
            if code in KEEP_CODES:
                if code == 0x8197:  # ＠
                    if has_text:
                        pages += 1
                        if max_pages is not None and pages >= max_pages:
                            break
                        out.extend(raw[i : i + clen])
                        has_text = False
                else:
                    out.extend(raw[i : i + clen])
            elif code == 0x8199 and has_text:  # ☆ -> treat as page break for clean screenshots
                pages += 1
                if max_pages is not None and pages >= max_pages:
                    break
                out.extend(b"\x81\x97")
                has_text = False
            i += clen
        else:
            out.extend(raw[i : i + 2])
            if code != 0x8140:
                has_text = True
            i += 2
    # Strip trailing ＠ since strview.lua appends ＠ε
    while out.endswith(b"\x81\x97"):
        del out[-2:]
    return bytes(out)


def le_sjis_to_viewer_bytes(raw: bytes, cols: int = 16) -> bytes:
    """Convert fixed-width LE-SJIS u16 sequence into BE-SJIS dialogue bytes with ￥ line wraps."""
    chars = []
    for i in range(0, len(raw) - 1, 2):
        code = struct.unpack_from("<H", raw, i)[0]
        if code in (0x0000, 0x8754):
            code = 0x8140
        chars.append(code)
    # Trim trailing spaces
    while chars and chars[-1] == 0x8140:
        chars.pop()
    out = bytearray()
    col = 0
    for code in chars:
        if col >= cols:
            out.extend(b"\x81\x8F")  # ￥
            col = 0
        out.append(code >> 8)
        out.append(code & 0xFF)
        col += 1
    return bytes(out)


def load_table_entry(exe: bytes, cdimg: bytes, table: str, index: int) -> bytes:
    """Extract one LE-SJIS fixed table entry and convert to BE-SJIS viewer bytes."""
    if table == "town_descs":
        base = 0x800ADD10 - EXE_BASE
        return le_sjis_to_viewer_bytes(exe[base + index * 32 : base + (index + 1) * 32], cols=16)
    if table == "title_load":
        base = 0x800B8068 - EXE_BASE
        return le_sjis_to_viewer_bytes(exe[base + index * 72 : base + (index + 1) * 72], cols=16)
    if table == "save_msgs":
        dec, _ = lzss.decompress(exe, 0x800AAC24 - EXE_BASE)
        return le_sjis_to_viewer_bytes(dec[index * 108 : (index + 1) * 108], cols=16)
    if table == "item_descs":
        dec, _ = lzss.decompress(exe, 0x800AB32C - EXE_BASE)
        return le_sjis_to_viewer_bytes(dec[index * 70 : (index + 1) * 70], cols=16)
    if table == "news_titles":
        dec, _ = lzss.decompress(cdimg, 2245 * 2048)
        return le_sjis_to_viewer_bytes(dec[index * 20 : (index + 1) * 20], cols=10)
    if table == "news_articles":
        dec, _ = lzss.decompress(cdimg, 2245 * 2048)
        base = 0x0A14 + index * 180
        return le_sjis_to_viewer_bytes(dec[base : base + 180], cols=16)
    raise ValueError(f"Unknown table {table!r}")


TABLE_TAG = {
    "town_descs": 0x10,
    "title_load": 0x11,
    "save_msgs": 0x12,
    "item_descs": 0x13,
    "news_titles": 0x14,
    "news_articles": 0x15,
}

CONTAINER_TAG = {
    "res": 0x00,
    **{f"town{i:02d}": 0x01 + i for i in range(16)},
    **{f"sky{i}": 0x20 + i for i in range(7)},
    "museum": 0x30,
}


def parse_range_spec(spec: str) -> tuple[str, list[int]]:
    name, rng = spec.split(":", 1)
    ids: list[int] = []
    for part in rng.split(","):
        if ".." in part:
            lo, hi = part.split("..", 1)
            ids.extend(range(int(lo, 0), int(hi, 0) + 1))
        else:
            ids.append(int(part, 0))
    return name, ids


def pack_queue(records: list[tuple[int, bytes]]) -> bytes:
    buf = bytearray()
    for rec_id, payload in records:
        if not payload:
            continue
        buf.extend(struct.pack("<IH", rec_id & 0xFFFFFFFF, len(payload)))
        buf.extend(payload)
    return bytes(buf)


def build_records(exe: bytes, cdimg: bytes, scripts: list[str], tables: list[str],
                  texts: list[str], max_pages: int | None) -> list[tuple[int, bytes]]:
    records: list[tuple[int, bytes]] = []
    for spec in scripts:
        cname, ids = parse_range_spec(spec)
        tag = CONTAINER_TAG[cname]
        for sid in ids:
            raw = load_script_raw(exe, cdimg, cname, sid)
            body = strip_script_for_viewer(raw, max_pages=max_pages)
            if body:
                records.append(((tag << 16) | sid, body))
    for spec in tables:
        tname, ids = parse_range_spec(spec)
        tag = TABLE_TAG[tname]
        for idx in ids:
            body = load_table_entry(exe, cdimg, tname, idx)
            if body:
                records.append(((0x80000000 | (tag << 16) | idx), body))
    for i, t in enumerate(texts):
        # Encode fullwidth Shift-JIS (convert ASCII to fullwidth for vanilla BIOS font preview)
        b = bytearray()
        for ch in t:
            if ch == "\n":
                b.extend(b"\x81\x8F")
            elif 0x21 <= ord(ch) <= 0x7E:
                b.extend(chr(ord(ch) + 0xFEE0).encode("cp932"))
            elif ch == " ":
                b.extend(b"\x81\x40")
            else:
                b.extend(ch.encode("cp932"))
        records.append((0xF0000000 | i, bytes(b)))
    return records


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    for cmd in ("build-queue", "run"):
        p = sub.add_parser(cmd)
        p.add_argument("--exe", default=str(ROOT / "work/disc/tree/SLPS_019.16"))
        p.add_argument("--cdimg", default=str(ROOT / "work/disc/tree/CDIMG.BIN"))
        p.add_argument("--scripts", nargs="*", default=[], help="e.g. res:2,44 town00:100..105 sky0:100")
        p.add_argument("--tables", nargs="*", default=[], help="e.g. town_descs:0..5 item_descs:0..3 news_articles:0")
        p.add_argument("--text", action="append", default=[], help="Custom string to preview in the box")
        p.add_argument("--max-pages", type=int, default=2, help="Max pages per dialogue script (0=all)")
        if cmd == "build-queue":
            p.add_argument("--out", required=True)
        else:
            p.add_argument("--rom", default=str(ROOT / "build/airs_en.cue"))
            p.add_argument("--out", required=True)
            p.add_argument("--frames", type=int, default=4500)
            p.add_argument("--sheet", action="store_true")

    a = ap.parse_args(argv)
    exe = Path(a.exe).read_bytes()
    cdimg = Path(a.cdimg).read_bytes()
    mp = None if a.max_pages == 0 else a.max_pages
    recs = build_records(exe, cdimg, a.scripts, a.tables, a.text, mp)
    if not recs:
        sys.exit("strview: no non-empty records selected")
    qbytes = pack_queue(recs)

    if a.cmd == "build-queue":
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_bytes(qbytes)
        print(f"Wrote {len(recs)} records ({len(qbytes)} B) to {a.out}")
        return 0

    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    qpath = out_dir / "queue.bin"
    qpath.write_bytes(qbytes)
    # Write a matching strings.tsv so textcover.py can verify coverage directly
    with (out_dir / "strings.tsv").open("w", encoding="utf-8", newline="\n") as f:
        f.write("# id\thex_id\n")
        for rec_id, _ in recs:
            f.write(f"s_{rec_id:08X}\t{rec_id:08X}\n")
    cmd_args = [
        sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "emu.py",
        a.rom, "--out", str(out_dir),
        "--script", str(ROOT / "tools/debug/strview.lua"),
        "--var", f"QUEUE_FILE='{qpath.resolve().as_posix()}'",
        "--frames", str(a.frames), "--smoke",
    ]
    if a.sheet:
        cmd_args.append("--sheet")
    return subprocess.run(cmd_args, cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
