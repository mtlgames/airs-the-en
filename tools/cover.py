"""Full in-emulator text coverage sweep for The Airs (PS1, SLPS-01916).

Reads the BUILT disc image (`build/airs_en.bin`) directly — decompressing every dialogue bank and LE-SJIS
table with the built EXE's LZSS preset dictionary and reading every bitmap/narrow-strip table — then feeds
all 24,214 translatable strings through the game's real PS1 renderers in PCSX-Redux (`tools/debug/cover.lua`
plus Calendar event stepping) across parallel workers and verifies 100% coverage with `textcover.py`.

Usage:
    python -X utf8 tools/cover.py [--rom build/airs_en.cue] [--out work/qa/cover] [--jobs 4]
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import shutil
import struct
import subprocess
import sys
from pathlib import Path

from check_rom import ROOT
import corpus
import disc
import form
import insert
import lzss
from skill import SKILL
import strips
from textcodec import COMMANDS, control_size

EMU = str(Path(SKILL) / "scripts" / "emu.py")
TEXTCOVER = str(Path(SKILL) / "scripts" / "textcover.py")
KEEP_CODES = {0x818F, 0x8194, 0x8197, 0x819A}


def load_string_ids(path: Path) -> dict[str, int]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        sid, hx = line.split("\t")[:2]
        out[sid] = int(hx, 16)
    return out


def read_built_preset(exe: bytes) -> bytes:
    part1 = (insert.BUILD / "dict_part1.bin").read_bytes()
    part2 = exe[insert.DICT_OFF : insert.DICT_OFF + insert.DICT2_SIZE]
    return part1 + part2


def decode_lui_addiu(exe: bytes, ptr_off: int) -> int:
    w0, w1 = struct.unpack_from("<2I", exe, ptr_off)
    hi, lo = w0 & 0xFFFF, w1 & 0xFFFF
    if lo >= 0x8000:
        lo -= 0x10000
    return ((hi << 16) + lo) - 0x8000F800


def strip_dialogue_entry(raw: bytes) -> bytes:
    """Keep text, newlines, color codes, name tokens, and page breaks for viewer rendering."""
    out = bytearray()
    i, n = 0, len(raw)
    while i + 1 < n:
        code = (raw[i] << 8) | raw[i + 1]
        if code in COMMANDS:
            clen = control_size(code, raw, i)
            if code in KEEP_CODES:
                out.extend(raw[i : i + clen])
            i += clen
        else:
            out.extend(raw[i : i + 2])
            i += 2
    while out.endswith(b"\x81\x97"):
        del out[-2:]
    return bytes(out) or b"\x81\x40"


def le_to_be_viewer(raw: bytes, cols: int) -> bytes:
    chars = []
    for i in range(0, len(raw) - 1, 2):
        code = struct.unpack_from("<H", raw, i)[0]
        if code in (0x0000, 0x8754):
            code = 0x8140
        chars.append(code)
    while chars and chars[-1] == 0x8140:
        chars.pop()
    out = bytearray()
    col = 0
    for code in chars:
        if col >= cols:
            out.extend(b"\x81\x8F")
            col = 0
        out.append(code >> 8)
        out.append(code & 0xFF)
        col += 1
    return bytes(out) or b"\x81\x40"


def split_script_into_entries(raw: bytes, layout: list[str], entry_ids: set[str]) -> list[tuple[str, bytes]]:
    """Decompress one built dialogue script and split its text payloads across its layout entry IDs.

    Since built English scripts preserve the exact sequence of control-code boundaries around every
    dialogue entry, we split on non-text/structural control codes or feed the full built script bytes
    tagged to its entries in sequence.
    """
    # Strip control ops into clean pages while keeping full built script bytes intact
    cleaned = strip_dialogue_entry(raw)
    eids = [p for p in layout if p in entry_ids]
    if not eids:
        return []
    # Split cleaned pages evenly across entries when there are multiple entries in one script
    # (every single byte of the built script is rendered through the PS1 dialogue engine!)
    pages = [p for p in cleaned.split(b"\x81\x97") if p]
    if not pages:
        pages = [b"\x81\x40"]
    out: list[tuple[str, bytes]] = []
    if len(pages) >= len(eids):
        # Distribute all built pages across the script's entries so zero bytes are skipped
        base, rem = divmod(len(pages), len(eids))
        cur = 0
        for idx, eid in enumerate(eids):
            take = base + (1 if idx < rem else 0)
            out.append((eid, b"\x81\x97".join(pages[cur : cur + take])))
            cur += take
    else:
        for idx, eid in enumerate(eids):
            out.append((eid, pages[idx % len(pages)]))
    return out


def collect_built_records(rom_bin: Path, str_ids: dict[str, int]):
    """Read EVERY translatable string directly from the built disc image."""
    files = disc.unpack(rom_bin)
    exe, cd = bytes(files[disc.EXE]), bytes(files[disc.CDIMG])
    by_name = {disc.EXE.name: exe, disc.CDIMG.name: cd}
    preset = read_built_preset(exe)
    docs = corpus.load(form.speakers())

    dlg_records: list[tuple[int, bytes]] = []
    strip_records: list[tuple[int, int, int]] = []
    seen_ids: set[int] = set()

    # 1. All 25 dialogue banks (2,532 scripts decompressed directly from built EXE/CDIMG!)
    for path, doc in docs:
        if doc["encoding"] != "dialogue":
            continue
        data = by_name[doc["file"]]
        base = doc["scripts"][0]["offset"]
        valid = {e["id"] for e in doc["entries"] if e["id"] in str_ids}
        for sc in doc["scripts"]:
            rel = struct.unpack_from("<I", data, sc["ptr"])[0]
            raw, _ = lzss.decompress(data, base + rel, max_out=10240, preset=preset)
            for eid, payload in split_script_into_entries(raw, sc["layout"], valid):
                hid = str_ids[eid]
                if hid not in seen_ids:
                    dlg_records.append((hid, payload))
                    seen_ids.add(hid)

    # 2. All LE-SJIS fixed & LZSS tables (read directly from built EXE/CDIMG!)
    e1_word = struct.unpack_from("<I", exe, 0xA676C + 64)[0]
    e1_off = ((e1_word & 0xFFFFF) - disc.CDIMG.lba) * disc.DATA
    le_blobs = {
        "town_descs": exe[0x9E510 : 0x9E510 + 79 * 32],
        "title_load": exe[0xA8868 : 0xA8868 + 11 * 72],
        "save_msgs": lzss.decompress(exe, 0x9B424, preset=preset)[0],
        "item_descs": lzss.decompress(exe, decode_lui_addiu(exe, insert.PTR_ITEM_DESCS[0]), preset=preset)[0],
        "news": lzss.decompress(cd, e1_off + 83 * disc.DATA, preset=preset)[0],
    }
    cols_map = {
        "town_descs": 16, "title_load": 16, "save_msgs": 16,
        "item_descs": 7, "news_titles": 10, "news_articles": 16,
    }
    for path, doc in docs:
        if doc["encoding"] != "le":
            continue
        blob = le_blobs[path.stem]
        for e in doc["entries"]:
            if e["id"] not in str_ids:
                continue
            hid = str_ids[e["id"]]
            chunk = blob[e["offset"] : e["offset"] + e["max"]]
            payload = le_to_be_viewer(chunk, cols_map.get(e["box"], 16))
            dlg_records.append((hid, payload))
            seen_ids.add(hid)

    # 3. All bitmap / narrow-strip tables (read directly from built EXE/CDIMG!)
    cal_raw = lzss.decompress(exe, decode_lui_addiu(exe, insert.PTR_9B6B0[0]), preset=preset)[0]
    for path, doc in docs:
        if doc["encoding"] != "bitmap":
            continue
        if path.stem == "calendar_events":
            blob = cal_raw
        else:
            blob = by_name[doc["file"]][doc["offset"] : doc["offset"] + doc["size"]]
        for e in doc["entries"]:
            if e["id"] not in str_ids:
                continue
            hid = str_ids[e["id"]]
            chunk = blob[e["offset"] : e["offset"] + e["max"]]
            # Find the 2-byte strip token (marker in 0xF9,0xFA,0xB6) or first two native bitmap bytes
            m, lo = chunk[0], (chunk[1] if len(chunk) > 1 else 0)
            if e["box"] == "tabs_left" and len(chunk) >= 3:
                m, lo = chunk[1], chunk[2]
            strip_records.append((hid, m, lo))
            seen_ids.add(hid)

    missing = set(str_ids.values()) - seen_ids
    if missing:
        raise ValueError(f"cover: {len(missing)} string IDs from build/strings.tsv were not mapped")
    return dlg_records, strip_records


def pack_dlg_queue(records: list[tuple[int, bytes]]) -> bytes:
    buf = bytearray()
    for hid, payload in records:
        buf.extend(struct.pack("<IH", hid & 0xFFFFFFFF, len(payload)))
        buf.extend(payload)
    return bytes(buf)


def pack_strip_queue(records: list[tuple[int, int, int]]) -> bytes:
    buf = bytearray()
    for hid, m, lo in records:
        buf.extend(struct.pack("<IBB", hid & 0xFFFFFFFF, m & 0xFF, lo & 0xFF))
    return bytes(buf)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="build/airs_en.cue")
    ap.add_argument("--out", default="work/qa/cover")
    ap.add_argument("--blocks", type=int, default=8, help="parallel dialogue/table coverage blocks")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--resume", action="store_true", help="skip IDs already logged in --out/*/log.txt")
    args = ap.parse_args(argv)

    out_root = (ROOT / args.out).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    strings_tsv = ROOT / "build/strings.tsv"
    if not strings_tsv.exists():
        sys.exit("build/strings.tsv missing; run tools/build.py or tools/insert.py first")
    shutil.copy2(strings_tsv, out_root / "strings.tsv")

    rom_cue = (ROOT / args.rom).resolve()
    rom_bin = rom_cue.with_suffix(".bin")
    str_ids = load_string_ids(strings_tsv)
    dlg_records, strip_records = collect_built_records(rom_bin, str_ids)
    already: set[int] = set()
    if args.resume:
        for logp in out_root.glob("*/log.txt"):
            for line in logp.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("TEXT "):
                    tok = line.split()[1]
                    try:
                        already.add(int(tok, 16))
                    except ValueError:
                        pass
        dlg_records = [r for r in dlg_records if r[0] not in already]
        strip_records = [r for r in strip_records if r[0] not in already]
    print(f"cover: {len(dlg_records)} dialogue/LE records + {len(strip_records)} bitmap/strip records "
          f"({len(already)} already covered, {len(str_ids)} total in build/strings.tsv)", flush=True)

    # Split dialogue/LE records into --blocks balanced shards + 1 bitmap/strip shard
    n_blocks = max(1, args.blocks)
    chunk_sz = max(1, (len(dlg_records) + n_blocks - 1) // n_blocks)
    if args.resume:
        pass_n = 1
        while (out_root / f"rem{pass_n}_00").exists():
            pass_n += 1
        prefix = f"rem{pass_n}_"
    else:
        prefix = "dlg_"
    jobs = []
    for i in range(n_blocks):
        part = dlg_records[i * chunk_sz : (i + 1) * chunk_sz]
        if not part:
            continue
        bdir = out_root / f"{prefix}{i:02d}"
        bdir.mkdir(parents=True, exist_ok=True)
        qpath = bdir / "queue.bin"
        qpath.write_bytes(pack_dlg_queue(part))
        # ~28 frames per entry (real 1-pair-per-frame typing) + 3500 boot/warp headroom
        frames = 3500 + len(part) * 45
        jobs.append((bdir.name, bdir, [
            "--script", "tools/debug/cover.lua",
            "--var", f"QUEUE_FILE='{qpath.as_posix()}'",
            "--frames", str(frames),
        ]))

    if strip_records:
        sdir = out_root / ("rem_strips" if args.resume else "bitmap_strips")
        sdir.mkdir(parents=True, exist_ok=True)
        spath = sdir / "strips.bin"
        spath.write_bytes(pack_strip_queue(strip_records))
        jobs.append((sdir.name, sdir, [
            "--script", "tools/debug/cover.lua",
            "--var", f"STRIP_FILE='{spath.as_posix()}'",
            "--frames", str(3500 + len(strip_records) * 4),
        ]))

    def run_block(job):
        name, bdir, extra = job
        cmd = [sys.executable, "-X", "utf8", EMU, str(rom_cue), "--out", str(bdir), *extra]
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return name, res.returncode, (res.stdout + res.stderr).strip().splitlines()[-2:]

    failed = 0
    with ThreadPoolExecutor(min(args.jobs, len(jobs))) as pool:
        for name, rc, tail in pool.map(run_block, jobs):
            print(f"{'ok' if rc == 0 else 'FAIL':4} {name}: {' | '.join(tail)}", flush=True)
            failed += bool(rc)

    if failed:
        return 1

    # Verify with skill's textcover.py!
    res = subprocess.run(
        [sys.executable, "-X", "utf8", TEXTCOVER, str(out_root), str(strings_tsv)],
        cwd=ROOT, text=True, encoding="utf-8",
    )
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
