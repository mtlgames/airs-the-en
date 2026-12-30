"""The texture rectangles a savestate's scene draws: which part of a sheet each label is cut from.

    python -X utf8 tools/debug/sprites.py [--tpage HEX] STATE..    tpage u v w h (screen x y) scenes, one line per rectangle

Walks the GPU ordering tables left in RAM. tpage is the texture page (x/64 + 16*(y/256)); u is in 4bpp texels."""
import struct
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIZE = 0x200000


def ram(path):
    """Main RAM out of an uncompressed PCSX-Redux state, found by the game's own code."""
    data = Path(path).read_bytes()
    exe = (ROOT / "work/orig.exe").read_bytes()
    probe = 0x40000  # code far from the patched regions
    at = data.find(exe[0x800 + probe:0x800 + probe + 64])
    if at < 0:
        raise ValueError(f"{path}: no RAM image found")
    start = at - 0x10000 - probe
    return data[start:start + SIZE]


def packets(mem):
    """{address: (next, words)} of everything that looks like a primitive."""
    words = memoryview(mem).cast("I")
    out = {}
    for i, tag in enumerate(words):
        count = tag >> 24
        if not 1 <= count <= 12 or (tag & 3) or i + count >= len(words):
            continue
        cmd = words[i + 1] >> 24
        if cmd in (0xE1, *range(0x64, 0x68), *range(0x2C, 0x30), *range(0x7C, 0x80), *range(0x74, 0x78)):
            out[i * 4] = tag & 0x1FFFFF, words[i + 1:i + 1 + count].tolist()
    return out, words


def rects(mem):
    found, words = packets(mem)
    seen = set()
    # Follow each chain from the ordering table so that a sprite knows the texture page set before it.
    pointed = {nxt for nxt, _ in found.values()}
    for head in [a for a in found if a not in pointed]:
        page, at = None, head
        for _ in range(20000):
            if at in found:
                nxt, body = found[at]
                n = 0
                while n < len(body):
                    cmd = body[n] >> 24
                    if cmd == 0xE1:
                        page, n = body[n] & 0x1F, n + 1
                    elif 0x64 <= cmd < 0x68 and n + 3 < len(body):
                        x, y = struct.unpack("<hh", struct.pack("<I", body[n + 1]))
                        yield page, body[n + 2] & 255, body[n + 2] >> 8 & 255, body[n + 3] & 0xFFFF, body[n + 3] >> 16, x, y
                        n += 4
                    elif cmd in range(0x74, 0x80) and n + 2 < len(body):
                        size = 8 if cmd < 0x78 else 16
                        x, y = struct.unpack("<hh", struct.pack("<I", body[n + 1]))
                        yield page, body[n + 2] & 255, body[n + 2] >> 8 & 255, size, size, x, y
                        n += 3
                    elif 0x2C <= cmd < 0x30 and n + 8 < len(body):
                        us, vs = [body[n + k] & 255 for k in (2, 4, 6, 8)], [body[n + k] >> 8 & 255 for k in (2, 4, 6, 8)]
                        x, y = struct.unpack("<hh", struct.pack("<I", body[n + 1]))
                        yield body[n + 4] >> 16 & 0x1F, min(us), min(vs), max(us) - min(us), max(vs) - min(vs), x, y
                        n += 9
                    else:
                        break
            elif at < SIZE - 4 and not at & 3 and words[at // 4] >> 24 == 0 and at not in seen:
                nxt = words[at // 4] & 0x1FFFFF  # an empty ordering-table slot
            else:
                break
            seen.add(at)
            if nxt == 0x1FFFFF or nxt == at:
                break
            at = nxt


def main(argv):
    only = int(argv[argv.index("--tpage") + 1], 16) if "--tpage" in argv else None
    states = [a for i, a in enumerate(argv) if a != "--tpage" and argv[i - 1:i] != ["--tpage"]]
    where = defaultdict(dict)
    for state in states:
        for page, u, v, w, h, x, y in rects(ram(state)):
            if (page is not None and 0 < w <= 256 and 0 < h <= 256 and -128 < x < 384 and -64 < y < 272  # else stale memory
                    and (only is None or page == only)):
                where[page, v, u, w, h][Path(state).stem] = x, y
    for (page, v, u, w, h), scenes in sorted(where.items()):
        print(f"{page:02x} {u:3} {v:3} {w:3}x{h:<3} " + " ".join(f"{s}({x},{y})" for s, (x, y) in list(scenes.items())[:4]))


if __name__ == "__main__":
    main(sys.argv[1:])
