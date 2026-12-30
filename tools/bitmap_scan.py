"""Inspect sprite text by EXE file offset, or find possible missed name fields.

    python -X utf8 tools/bitmap_scan.py 0x9fbc8 0x9fef0 --stride 8
    python -X utf8 tools/bitmap_scan.py
"""
import argparse
import re

from build import ROM
import check_rom
import disc
from extract import EXE, fixed_blocks
from tbl import Table


def candidates(exe, cd):
    # Require some diversity to keep gradients, runs of pixel values and
    # repeated instructions from obscuring names. Hits still need inspection.
    mapped = [(b.offset, b.offset + len(b.raw)) for _, b, _, _ in fixed_blocks(exe, cd)
              if b.file == EXE and not b.packed]
    pattern = rb"(?:[\x5d-\xad\x53]{4,}|[\x01-\x50]{6,})(?=\x00|\xff)"
    for match in re.compile(pattern).finditer(exe, 0x800):
        pos = match.start()
        if 0x5f00 <= pos < 0x90800:  # executable instructions
            continue
        if any(start <= pos < end for start, end in mapped):
            continue
        if 4 <= len(match[0]) <= 12 and len(set(match[0])) >= 4 and max(match[0]) - min(match[0]) >= 32:
            yield pos, match[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bounds", nargs="*", type=lambda n: int(n, 0))
    parser.add_argument("--stride", type=int, default=8)
    args = parser.parse_args()
    check_rom.check()
    files = disc.unpack(ROM)
    exe = files[disc.EXE]
    table = Table.load(check_rom.ROOT / "tbl/bitmap.tbl")
    if not args.bounds:
        rows = candidates(exe, files[disc.CDIMG])
    elif len(args.bounds) == 2 and 0 <= args.bounds[0] < args.bounds[1] <= len(exe) and args.stride > 0:
        start, end = args.bounds
        rows = ((i, exe[i:min(i+args.stride, end)]) for i in range(start, end, args.stride))
    else:
        parser.error("supply start and exclusive end in EXE file bytes, with positive stride")
    for pos, raw in rows:
        text, _ = table.decode(raw, length=len(raw))
        print(f"{pos:06X} {pos+0x8000F800:08X} {raw.hex()} {text!r}")


if __name__ == "__main__":
    main()
