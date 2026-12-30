"""Build the full marker corpus in memory. No translations written to script/."""
import json
import struct
import subprocess

import disc
import latin
import lzss
from check_rom import ROOT
from textcodec import Codec, TOKEN, swap_words

BUILD = ROOT / "build"
QA = ROOT / "work/qa/marker"
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
WIDTHS = dict(save_msgs=36, title_load=36, news_articles=36, news_titles=20,
              item_descs=14, town_descs=32)


def tag(index):
    if not 0 <= index < 36**3:
        raise ValueError(index)
    return "".join(DIGITS[index // n % 36] for n in (1296, 36, 1))


def sample(key, length):
    if length <= 4:
        return key[-length:].ljust(length, "W")
    if length == 5:
        return f"[{key}]"
    return (f"[{key}]" + " The quick brown fox jumps over  " * (length//32+1))[:length-1] + "W"


def name_operand(op):
    # The game indexes the 24-word buffer by the trailing byte minus 0x60.
    if op == "[name:￥]":
        return "[name:L]"
    if op.startswith("[name:") and op[6] in "012345":
        return f"[name:{chr(65+int(op[6]))}]"
    return op


def segments(text, width):
    return r"\n".join(text[i:i+width] for i in range(0, len(text), width))


def dialogue(row, key, codec):
    """Preserve every instruction and split. Short fragments share the row ID."""
    out = bytearray()
    jp, en = [], []
    pos = 0
    for match in [*TOKEN.finditer(row["jp"]), None]:
        literal = row["jp"][pos:match.start() if match else None]
        if literal:
            indent = "  " if literal.startswith("　") and len(literal) > 1 else ""
            width = len(literal) * 2
            if row["id"] in ("res_099_000C", "res_099_003E", "museum_100_0012"):
                width = 30
            text = indent + sample(key, width-len(indent))
            out.extend(latin.pairs(text))
            jp.append(literal)
            en.append(text)
        if match:
            op = name_operand(match[0])
            out.extend(codec.encode(op, "dialogue"))
            if op == "[n]":
                en.append("\n")
                jp.append("\n")
            elif op.startswith("[name:"):
                en.append("WW")
                jp.append("Ｗ")
            pos = match.end()
    def visible(lines):
        return r"\n".join(segments(s, 32) for s in "".join(lines).split("\n"))
    return out, visible(jp), visible(en)


def card_title(key):
    # Preserve SJIS digit high bytes and the 'a' prefix updated in place by 383B0.
    text = "ID"+key+"??????Slot00 1/00 am00:00C0"
    wide = "".join(chr(ord(c)+0xfee0) if c != " " else "　" for c in text)
    return wide.encode("cp932"), text


def fixed(row, key, encoding):
    n, box = row["max"], row["box"]
    if encoding == "le":
        w = WIDTHS[box]
        text = "".join(sample(key, min(w, n-i)) for i in range(0, n, w))
        return swap_words(latin.pairs(text)), row["jp"].replace("[pad]", "　"), segments(text, w)
    if encoding == "be":
        # This field goes to the console's memory-card manager, never to our hook.
        raw, text = card_title(key)
        return raw, row["jp"], raw.decode("cp932")
    left = box == "tabs_left"
    right = box == "tabs_right"
    size = 6 if box == "exit" else n-int(left or right)
    text = (key[-size:] + "WMixWiMW"*3)[:size]
    if box == "defaults" and row["offset"] in (0, 6):
        text = text[:-1] + " "
    if box == "inventory_full" and row["offset"] == 0x42:
        text = key[-2:] + "   " + key  # the game inserts an icon at columns 2..4
    raw = bytes(0 if c == " " else 0xBA + (ord(c)-65) if c.isupper() else
                0xD4 + (ord(c)-97) if c.islower() else 0xEE+int(c) for c in text)
    if right:
        raw += b"\xf8"
    if left:
        raw = b"\xb9"+raw
    # The game's bitmap font consumes exactly one sprite per source byte.
    jp = row["jp"].removesuffix("[F8]").removeprefix("←").rstrip()
    return raw.ljust(n, b"\0"), "".join(c if c.isascii() else "W" for c in jp), text


def put(data, start, limit, payload, name):
    if len(payload) > limit - start:
        raise ValueError(f"{name} needs {len(payload)} bytes, only {limit-start} available")
    data[start:limit] = payload.ljust(limit-start, b"\0")


def pack(raw):
    packed = lzss.compress(bytes(raw))
    if lzss.decompress(packed) != (raw, len(packed)):
        raise ValueError("failed LZSS roundtrip")
    return packed


def load_codec():
    return Codec({k: (ROOT / f"tbl/{k}.tbl").read_text("utf-8").splitlines() for k in ("bitmap", "jp")})


def install_font(exe):
    """Assemble the paired-letter hook and font into the EXE and check nothing else moved."""
    original = bytes(exe)
    temp = BUILD / "marker.exe"
    temp.write_bytes(original)
    (BUILD / "ascii.bin").write_bytes(latin.font())
    subprocess.run([ROOT / "tools/armips/armips.exe", "tools/asm/pairs.asm", "-erroronwarning"],
                   cwd=ROOT, check=True)
    exe[:] = temp.read_bytes()
    lo, hi = 0x1AF34-0xF800, 0xBB054-0xF800
    date = 0x38470-0xF800
    if (len(exe) != len(original) or exe[lo:lo+4] == original[lo:lo+4]
            or exe[:lo] != original[:lo] or exe[lo+4:date] != original[lo+4:date]
            or exe[date+0x50:hi] != original[date+0x50:hi]
            or exe[hi+2160:] != original[hi+2160:] or latin.font() not in exe[hi:hi+2160]):
        raise ValueError("unexpected assembly output")


def install(files):
    QA.mkdir(parents=True, exist_ok=True)
    codec = load_codec()
    by_name = {f.name: data for f, data in files.items()}
    install_font(files[disc.EXE])
    lines =["id\tgroup\tjp\ten\tmarker"]
    variants = []
    sizes = []
    for path in sorted((ROOT / "script").glob("*.json")):
        doc = json.loads(path.read_text("utf-8"))
        data, encoding = by_name[doc["file"]], doc["encoding"]
        rows = {}
        for row in doc["entries"]:
            if row["status"] == "data":
                continue
            key = tag(len(lines))
            if encoding == "dialogue":
                raw, jp, en = dialogue(row, key, codec)
            else:
                raw, jp, en = fixed(row, key, encoding)
                if len(raw) != row["max"]:
                    raise ValueError(row["id"])
            rows[row["id"]] = raw
            lines.append("\t".join([row["id"], row["box"], jp, en, key]))
            for group in {"item_names": ("shop_item", "spec_item"),
                          "attacks": ("reward_attack",)}.get(row["box"], ()):
                variants.append("\t".join([row["id"]+"#"+group, group, jp, en, key]))
        if encoding == "dialogue":
            start = doc["scripts"][0]["offset"]
            payload = bytearray()
            for script in doc["scripts"]:
                body = b"".join(rows[p] if p in rows else codec.encode(p, "dialogue") for p in script["layout"])
                if len(body) > 10240:
                    raise ValueError(f"{path.stem} {script['number']} too large")
                struct.pack_into("<I", data, script["ptr"], len(payload))
                payload.extend(pack(body))
            limit = doc["limit"]
        else:
            start = doc["offset"]
            limit = start + doc.get("packed", doc["size"])
            payload = bytearray(lzss.decompress(data, start)[0] if "packed" in doc else data[start:limit])
            for row in doc["entries"]:
                if row["id"] in rows:
                    pos = row["offset"]
                    payload[pos:pos+row["max"]] = rows[row["id"]]
            if "packed" in doc:
                payload = pack(payload)
        put(data, start, limit, payload, path.stem)
        sizes.append(f"{path.stem}\t{len(payload)}\t{limit-start}")
    for group, text in (("dialogue_plain", bytes(range(64, 96)).decode()),
                        ("dialogue_last", "Fourth row with the arrow -> W")):
        variants.append("\t".join(["probe_"+group, group, "", text, "QA"]))
    (QA / "text.tsv").write_text("\n".join(lines+variants)+"\n", "utf-8")
    (QA / "banks.tsv").write_text("\n".join(sizes)+"\n", "utf-8")
    print(f"{len(lines)-1} markers, {len(sizes)} banks")
