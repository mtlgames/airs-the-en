# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `disc.md` | Prior work, ISO layout, `CDIMG.BIN` master table (`0x800B5F6C`), dynamic slots, STR/XA LBAs, fixed-LBA rebuild | **verified** (disassembly and byte-identical repack, unused gap roles marked guess) |
| `compression.md` | LZSS bitstream (`0x80015E40`), roundtrip recompressor, `0x80`/`0x800` sub-block container headers | **verified** (disassembly and roundtrip of all 2,532 scripts, compressed text tables and graphics) |
| `text.md` | All 3 text encodings (BE-SJIS scripts, LE-SJIS fixed tables, 1-byte custom font tables), all 2,532 scripts, complete control code table | **verified** (disassembly + full 2,532-script control-code walk, 0 errors) |
| `font.md` | Both font engines (`0x8001AE74` BIOS `Krom2RawAdd` + 7 callers; `e1_s57` 1-byte bitmap font + `0x800C17CC`), Phase 5 English plan | **verified** (disassembly + rendered font atlas) |
| `memory.md` | `SLPS_019.16` header, RAM map, task scheduler & game-state variables, verified EXE free-space caves | **verified** (disassembly + live Phase 2 warp/save/strview runs + `watch.lua` free-space sweep) |
| `graphics.md` | Complete graphics-text survey: 29 unique textures (with duplicate counts across `CDIMG.BIN`) | **verified** (full static sweep + OCR + visual inspection) |
| `movies.md` | STR v2 format, the Japanese text burned into six movies, how `tools/movies.py` replaces it | **verified** (bit-exact parse, tests, ffmpeg) |
