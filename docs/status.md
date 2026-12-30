# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started; phase 1 finished 2026-12-30). Last build: an unpatched copy of the dump.
- **Done:**
  - Phase 0: template filled in, dump pinned in `rom.sha1`, pre-commit hook + guard hook wired, PCSX-Redux QA fork +
    SCPH-5500 BIOS + mkpsxiso, armips, xdelta3 fetched into `tools/`, selfcheck & boot smoke pass.
  - Phase 1: full reverse engineering recorded in `docs/re/` (`disc.md`, `compression.md`, `text.md`, `font.md`,
    `memory.md`, `graphics.md`, `README.md`), plus reusable LZSS codec `tools/lzss.py` with unit tests
    (`tests/test_lzss.py`, 6/6 passing):
    - Confirmed no prior English fan translation, script dump, or public tools exist for *The Airs* (`SLPS-01916`).
    - Mapped all 108 `CDIMG.BIN` entries (`0x800B5F6C`), dynamic slots 50 & 52, STR/XA hardcoded LBA tables, and
      exact LZSS codec (`0x80015E40`).
    - Decompressed and walked all **2,532 dialogue scripts** (100 EXE resident + 2,432 across 24 `CDIMG.BIN`
      containers; 2,278,672 B decompressed, 35 verified control codes, 0 errors), plus all LE-SJIS fixed/LZSS tables
      (town descs, save/load, item/part descs, News Market) and all 1-byte custom font tables (`0x800C17CC`,
      including duplicate battle God Skills `0x800C33E1` & weapon attacks `0x800C36EE`).
    - Mapped both font engines (`0x8001AE74` BIOS `Krom2RawAdd` with all 7 callers + `e1_s57` 248-glyph bitmap font
      which already has `A-Z`, `a-z`, `0-9`).
    - Completed graphics-text survey (`docs/re/graphics.md`): all **29 unique Japanese textures** catalogued with
      duplicate copy counts (16× town race/clock, 7× sky HUD, 14 town banners, 6 world-map slides, title, museum/option
      key-config overlay, global UI, status/garage), plus live emulator checks of Title, Load, and Option screens.
    - Flagged `0x800DF218..0x800DF800` as live BSS (never write there) and listed free-space candidates for `watch.lua`.
- **Next:** phase 2 (Debug tool).
  - Build `tools/debug/warp.lua` and `tools/debug/scenes.tsv` using the discovered warp hooks: resident EXE debug/warp
    scripts `res[99]` (`ショートカット`, town warp menu) and `res[2]` (`エンフラいろいろチェック`), script loader
    `0x8001BBC4(id)`, CD group loader `0x8003388C(group)`, and state vars `0x800DF390` (scene mode), `0x800DF588` (town
    ID), `0x800DF500` (dialogue ptr).
  - Build the string viewer (show any dialogue script / LE-SJIS / 1-byte string in the game's own box), save editor
    for `BISLPS-0191600000000` (verify checksum/format), and run `watch.lua` on free-space candidates in `docs/re/memory.md`.
  - Pass `scene_states.py regen tools/debug/scenes.tsv ...` from cold boot and `--sav-cases`.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (scripted input works); Redump hash comparison; FMV audio
  tracks (`ALLMOV.STR`, `S1..S6_2`) for spoken Japanese (check in Phase 2/6); free-space candidates in `docs/re/memory.md`
  (verify with `watch.lua` in Phase 2).
- **Waiting on the user:** nothing.
