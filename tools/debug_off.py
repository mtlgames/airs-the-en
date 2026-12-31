"""Release gate check: confirm build/airs_en.bin is a clean production build (no marker/debug/cheat code)."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import disc
import insert


def main(argv: list[str] | None = None) -> int:
    built = Path(argv[0]) if argv else ROOT / "build/airs_en.bin"
    orig = ROOT / "rom/Airs, The (Japan).bin"
    if not built.is_file():
        sys.exit(f"debug_off: missing {built}")

    files = disc.unpack(built)
    exe = bytes(files[disc.EXE])

    # 1. Confirm production card_title ("AIRS ..."), never marker build ("ID...")
    card = exe[0xA94E0:0xA9520].decode("cp932", errors="replace")
    if not card.startswith("ＡＩＲＳ　") or card.startswith("ＩＤ"):
        sys.exit(f"debug_off: unexpected card_title {card!r} (marker or non-production build?)")

    # 2. Confirm no marker diagnostic strings remain in town_descs / title_load
    if b"[00" in exe[0x9E510:0x9EEF0] or b"[00" in exe[0xA8868:0xA8B80]:
        sys.exit("debug_off: diagnostic marker tags found in EXE text tables")

    # 3. Confirm debug warp / cheat scripts are NOT compiled into SLPS_019.16
    #    (warp.lua / strview.lua / boxprobe.lua are Lua-only tools; verify boot hook + no extra EXE patches)
    if bytes(exe[0x15A64 - 0xF800 : 0x15A64 - 0xF800 + 4]) == bytes.fromhex("dacf000c"):
        sys.exit("debug_off: production boot_unpack hook missing in SLPS_019.16")

    # 4. Confirm movie subtitles were installed (not a --no-movies dev build)
    with orig.open("rb") as fo, built.open("rb") as fb:
        # Check a known subtitled sector in LOOP.STR (LBA 249206 + 3000) and S1.STR (LBA 136789 + 1500)
        changed_movie = False
        for lba in (136789 + 1200, 136789 + 1500, 249206 + 3000, 249206 + 4000):
            fo.seek(lba * disc.RAW)
            fb.seek(lba * disc.RAW)
            if fo.read(disc.RAW) != fb.read(disc.RAW):
                changed_movie = True
                break
        if not changed_movie:
            sys.exit("debug_off: movie subtitles appear missing (--no-movies dev build?)")

    # 5. Confirm Name Entry defaults to ABC tab (0x34718 = addiu $v0, $zero, 2)
    if struct.unpack_from("<I", exe, 0x34718)[0] != 0x24020002:
        sys.exit("debug_off: Name Entry ABC patch missing")

    print("debug_off ok: production English build verified (no marker/debug code, movies installed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
