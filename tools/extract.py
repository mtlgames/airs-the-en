"""Extract the original script and check all text ranges against the pinned disc."""
import argparse
from collections import Counter
from dataclasses import dataclass
from itertools import groupby
import json
import re
import struct

from build import ROM
import check_rom
import disc
import lzss
from textcodec import Codec, INLINE, tables

ROOT = check_rom.ROOT
EXE = disc.EXE.name
CD = disc.CDIMG.name


@dataclass
class Block:
    file: str
    offset: int
    raw: bytes
    packed: int = 0
    ptr: int | None = None

    def info(self):
        info = {"offset": self.offset, "size": len(self.raw)}
        if self.packed:
            info["packed"] = self.packed
        if self.ptr is not None:
            info["ptr"] = self.ptr
        return info


def require(ok, message):
    if not ok:
        raise ValueError(message)


def entry(exe, index):
    word = struct.unpack_from("<I", exe, 0xA676C + 64 * index)[0]
    start = ((word & 0xFFFFF) - disc.CDIMG.lba) * disc.DATA
    return start, start + (word >> 20) * disc.DATA


def dialogue_blocks(exe, cd):
    """Read every pointer, bounding each stream by its successor or the next asset."""
    banks = [("res", EXE, exe, 0x98E4C, 0x98314, 0x98E4C)]
    towns = struct.unpack_from("<16I", exe, 0xBA4)
    for index in [*range(3, 48, 2), 97]:
        start, end = entry(exe, index)
        if index < 35:
            town = (index - 3) // 2
            name, ptr = f"town{town:02}", start + towns[town]
            # The final sectors are an opcode-2 map/event stream, not script space.
            cmd = struct.unpack_from("<I", exe, 0xA676C + 64 * index + 8)[0]
            require(cmd >> 28 == 2, name)
            end = start + ((cmd >> 16) & 0xFFF) * disc.DATA
        elif index == 97:
            name, ptr = "museum", start + 70 * disc.DATA
        else:
            name, ptr = f"sky{(index-35)//2}", start + 81 * disc.DATA
        banks.append((name, CD, cd, ptr, ptr + disc.DATA, end))

    for name, source, data, ptr, base, end in banks:
        first, count = (0, 100) if source == EXE else (100, 512)
        pointers = struct.unpack_from(f"<{count}I", data, ptr)
        scripts = {}
        cursor = base
        for i, off in enumerate(pointers):
            if first and i and off == 0:
                require(not any(pointers[i:]), f"{name}: hole in pointer table at {i}")
                break
            require(base + off == cursor, f"{name}:{first+i}: stream gap or overlap")
            raw, size = lzss.decompress(data, cursor, max_out=10240)
            scripts[first+i] = Block(source, cursor, raw, size, ptr + i*4)
            cursor += size
        require(cursor <= end and not any(data[cursor:end]), f"{name}: unexplained stream tail")
        yield name, end, scripts


# Each record is (box, count, stride, non-text prefix, FF-terminated).
# None marks a data-only record. Offsets are in SLPS_019.16, not RAM addresses.
def fixed_blocks(exe, cd):
    def direct(name, start, end, rows, encoding="bitmap"):
        return name, Block(EXE, start, bytes(exe[start:end])), encoding, rows

    yield direct("save_slots", 0xF44, 0xF8C, [("save_slots", 3, 24)])
    yield direct("town_descs", 0x9E510, 0x9EEF0, [("town_descs", 79, 32)], "le")
    yield direct("title_load", 0xA8868, 0xA8B80, [("title_load", 11, 72)], "le")
    yield direct("card_title", 0xA94E0, 0xA9520, [("card_title", 1, 64)], "be")
    news = entry(exe, 1)[0] + 83 * disc.DATA
    for name, source, pos, rows in [
        ("save_msgs", EXE, 0x9B424, [("save_msgs", 22, 108)]),
        ("item_descs", EXE, 0x9BB2C, [("item_descs", 232, 70)]),
        ("news", CD, news, [("news_titles", 129, 20), ("news_articles", 128, 180)]),
    ]:
        raw, size = lzss.decompress(exe if source == EXE else cd, pos)
        yield name, Block(source, pos, raw, size), "le", rows
    cal_raw, cal_size = lzss.decompress(exe, 0x9B6B0)
    yield "calendar_events", Block(EXE, 0x9B6B0, cal_raw, cal_size), "bitmap", [("calendar_events", 41, 84, 2)]
    yield direct("menu", 0x967D4, 0x97304, [
        ("item_names", 232, 10), ("exit", 1, 10), (None, 1, 2),
        ("tune", 3, 10), (None, 1, 2), ("menu_skills", 50, 10),
    ])
    yield direct("defaults", 0x979FC, 0x97A14, [("defaults", 4, 6)])
    yield direct("models", 0x9E29C, 0x9E2B0, [("models", 3, 6), (None, 1, 2)])
    yield direct("characters", 0x9FBC8, 0x9FEF0, [("characters", 101, 8)])
    yield direct("categories", 0x9FEF4, 0x9FF94, [("categories", 20, 8)])
    yield direct("npc", 0xA16A4, 0xA1E94, [("npc", 254, 8)])
    # The game writes the player's name into slot 0 at runtime.
    yield direct("teams", 0xA1E94, 0xA1F34, [(None, 1, 8), ("teams", 19, 8)])
    yield direct("keyboard", 0xB21BC, 0xB2324, [
        ("keys", 10, 10), ("tabs_left", 1, 7), ("tabs_right", 1, 10), (None, 1, 3),
    ] * 3)
    yield direct("random_names", 0xB2324, 0xB24A4, [("random_names", 64, 6)])
    yield direct("battle", 0xB3B58, 0xB3FF0, [
        (None, 1, 8), ("rewards", 3, 8, 2, True), (None, 1, 32),
        ("inventory_full", 3, 10, 2, True), (None, 1, 2),
        ("level_up", 4, 10, 2, True), ("battle_skills", 48, 16, 6, True),
        (None, 1, 12), ("attacks", 26, 10, 2),
    ])
    yield direct("retire", 0xCF790, 0xCF794, [("retire", 1, 4)])


def fixed_doc(block, encoding, rows, codec, lang):
    doc = {"file": block.file, "encoding": encoding, **block.info(), "data": [], "entries": []}
    cursor = 0

    def data(n):
        nonlocal cursor
        if n:
            doc["data"].append([cursor, n])
            cursor += n

    def records(box, count, stride, prefix=0, terminated=False):
        nonlocal cursor
        for _ in range(count):
            if box is None:
                data(stride)
                continue
            end = cursor + stride
            data(prefix)
            raw = block.raw[cursor:end]
            if terminated:
                raw = raw.split(b"\xff", 1)[0]
            if raw:
                jp = codec.fixed(raw, encoding)
                source = "C" if block.file == CD else "E"
                key = f"{source}{block.offset:06X}_{cursor:04X}"
                editable = box != "keys" and jp.strip(" 　")
                row = {"id": key, "offset": cursor, "box": box, "max": len(raw),
                       "jp": jp, lang: "", "status": "todo" if editable else "data"}
                doc["entries"].append(row)
                cursor += len(raw)
            data(end - cursor)

    for row in rows:
        records(*row)
    require(cursor == len(block.raw), f"{block.offset:#x}: record length mismatch")
    return doc


def dialogue_doc(bank, limit, scripts, codec, lang, counts):
    doc = {"file": next(iter(scripts.values())).file, "encoding": "dialogue",
           "limit": limit, "scripts": [], "entries": []}
    for number, block in scripts.items():
        layout = []
        doc["scripts"].append({"number": number, **block.info(), "layout": layout})
        tokens = codec.dialogue(block.raw, counts)
        speaker = ""
        choice = False
        for inline, group in groupby(tokens, lambda t: t[1] is None or t[1] in INLINE):
            parts = list(group)
            text = "".join(t[2] for t in parts)
            if inline and any(cmd is None and part.strip("　") for _, cmd, part in parts):
                pos = parts[0][0]
                key = f"{bank}_{number:03}_{pos:04X}"
                layout.append(key)
                doc["entries"].append({"id": key, "offset": pos,
                                       "box": "museum" if bank == "museum" else
                                              "choice" if choice else "dialogue",
                                       "speaker": speaker, "jp": text, lang: "", "status": "todo"})
            else:
                if layout and layout[-1].startswith("[") and text.startswith("["):
                    layout[-1] += text
                else:
                    layout.append(text)
            for _, cmd, token in parts:
                if cmd == "portrait":
                    speaker = token.removeprefix("[portrait:")[:-1]
                if cmd == "choices":
                    choice = True
                elif cmd in ("choose", "page", "end"):
                    choice = False
    return doc


def verify(doc, blocks, codec):
    """Walk the serialized layout. Account for each original byte exactly once."""
    encoding = doc["encoding"]
    rows = {row["id"]: row for row in doc["entries"]}
    require(len(rows) == len(doc["entries"]), "duplicate ID")
    if encoding == "dialogue":
        require(len(doc["scripts"]) == len(blocks), "missing script")
        for script, (number, block) in zip(doc["scripts"], blocks.items()):
            require(script["number"] == number, "wrong script number")
            cursor = 0
            for part in script["layout"]:
                if part.startswith("[") or part.startswith("　"):
                    jp = part
                else:
                    row = rows.pop(part)
                    require(row["offset"] == cursor, f"{part}: offset mismatch")
                    jp = row["jp"]
                raw = codec.encode(jp, encoding)
                require(raw == block.raw[cursor:cursor+len(raw)], f"{number}:{cursor:#x}: roundtrip")
                cursor += len(raw)
            require(cursor == len(block.raw), f"{number}: incomplete script")
        require(not rows, "unreferenced dialogue")
    else:
        spans = list(doc["data"])
        for row in rows.values():
            pos = row["offset"]
            raw = codec.encode(row["jp"], encoding)
            require(raw == blocks.raw[pos:pos+row["max"]], f"{row['id']}: roundtrip")
            spans.append([pos, len(raw)])
        cursor = 0
        for pos, size in sorted(spans):
            require(pos == cursor and size > 0, f"gap or overlap at {cursor:#x}")
            cursor += size
        require(cursor == len(blocks.raw), "incomplete fixed range")


def compare(doc, expected, lang):
    """Allow translations and editorial fields while keeping source metadata immutable."""
    require(doc.keys() == expected.keys(), "unexpected top-level keys")
    for key in expected.keys() - {"entries"}:
        require(doc[key] == expected[key], f"changed {key}")
    require(len(doc["entries"]) == len(expected["entries"]), "entry count changed")
    for row, original in zip(doc["entries"], expected["entries"]):
        for field, value in original.items():
            if field == lang:
                require(isinstance(row.get(lang), str), f"missing {lang} in {original['id']}")
            elif field == "status" and value != "data":
                require(row.get(field) and row[field] != "data", f"lost text {original['id']}")
            else:
                require(row.get(field) == value, f"changed {field} in {original['id']}")


def extract(files, root, lang="en", check=False, force=False):
    exe, cd = files[disc.EXE], files[disc.CDIMG]
    banks = list(dialogue_blocks(exe, cd))
    fixed = list(fixed_blocks(exe, cd))
    words = set()
    for _, _, scripts in banks:
        for block in scripts.values():
            words.update(x for x, in struct.iter_unpack(">H", block.raw))
    for _, block, encoding, _ in fixed:
        if encoding != "bitmap":
            fmt = "<H" if encoding == "le" else ">H"
            words.update(x for x, in struct.iter_unpack(fmt, block.raw))
    lines = tables(exe, words)
    codec = Codec(lines)
    counts = Counter()
    docs = {}
    for name, limit, scripts in banks:
        docs[name] = dialogue_doc(name, limit, scripts, codec, lang, counts), scripts
        counts["scripts"] += len(scripts)
        counts["bytes"] += sum(len(b.raw) for b in scripts.values())
    for name, block, encoding, rows in fixed:
        docs[name] = fixed_doc(block, encoding, rows, codec, lang), block
        counts["fixed_bytes"] += len(block.raw)
    npc = docs["npc"][0]
    pointers = struct.unpack_from("<16I", exe, 0x1B58)
    npc["town_offsets"] = [ptr - 0x8000F800 - npc["offset"] for ptr in pointers]
    for pos in npc["town_offsets"]:
        require(pos in range(0, npc["size"], 8), f"bad NPC name pointer at +{pos:#x}")
        # 80030EB4 copies the six live companion sprites over this placeholder.
        # The two remaining spaces must stay blank.
        npc["entries"][pos//8]["status"] = "data"
    for key, value in dict(scripts=2532, bytes=2278672, glyphs=570789, ops=243836,
                           fixed_bytes=59128).items():
        require(counts[key] == value, f"{key}: {counts[key]} != {value}")

    targets = {root / "tbl" / f"{name}.tbl": "\n".join(data) + "\n" for name, data in lines.items()}
    if check:
        for path, content in targets.items():
            require(path.read_text(encoding="utf-8") == content, f"{path}: stale table")
        require({p.stem for p in (root / "script").glob("*.json")} == docs.keys(), "script file set changed")
    ids = set()
    for name, (expected, blocks) in docs.items():
        path = root / "script" / f"{name}.json"
        if check:
            doc = json.loads(path.read_text(encoding="utf-8"))
            compare(doc, expected, lang)
        else:
            doc = expected
            targets[path] = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
        verify(doc, blocks, codec)
        for row in doc["entries"]:
            require(row["id"] not in ids, f"duplicate {row['id']}")
            ids.add(row["id"])
            counts[doc["encoding"]] += 1
    if not check:
        write_sources(targets, force)
    return counts


def write_sources(targets, force=False):
    for path in targets:
        if path.exists() and not force:
            raise FileExistsError(f"{path} exists. Use --check to verify or --force to discard translations.")
    for path, content in targets.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify tracked sources without writing")
    mode.add_argument("--force", action="store_true", help="replace existing files, losing translations")
    parser.add_argument("--lang", default="en", help="translation field (default en)")
    args = parser.parse_args()
    if not re.fullmatch("[a-z]{2}", args.lang) or args.lang in ("jp", "id"):
        parser.error("expected a two-letter language field distinct from jp and id")
    check_rom.check()
    result = extract(disc.unpack(ROM), ROOT, args.lang, args.check, args.force)
    print("Original text coverage and byte roundtrips passed:", dict(result))
