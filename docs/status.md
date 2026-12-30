# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). Last build is the byte-identical Japanese disc.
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
  - Phase 2: debug tool, save editor, string viewer, and `watch.lua` free-space verification:
    - Built `tools/debug/warp.lua` + `tools/debug/scenes.tsv` (43 cold-boot scenes covering title, load, option,
      key config, museum, name entry, all 6 main menu views, buy/sell/tune shops, alarm clock, race ranking, save
      screen, bounty info, dialogue choice, race results, world map, all 16 towns, sky zones, battle, and ending
      credits; zero `--debugger` needed; opt-in `GOD`/`NOENC`/`FAST` cheats).
    - Built `tools/debug/save.py` + `tools/debug/save_layout.md` (`tests/test_save.py`) for PS1 `.mcd` saves
      (`BISLPS-019160000000A..O`, u32 LE byte-sum checksum at `+0xB60`) and generated verified fixtures in
      `work/saves/` (`base.mcd`, `edited_town7.mcd`, `stress_max.mcd`).
    - Passed full cold-boot `scene_states.py regen` with `--sav-cases`: **46/46 ok** (43 scenes -> `work/states/`,
      3 save cases, 0 `SAME PICTURE` warnings, proof shots visually verified).
    - Built `tools/debug/strview.lua` + `tools/debug/strview.py` (`tests/test_strview.py`) to render any dialogue
      script or LE-SJIS table string in the game's own box and emit `TEXT <hex_id>` for `textcover.py` (verified
      live: 7/7 strings shown, 0 failing).
    - Verified free-space candidates via `watch.lua` + static xref scan (`docs/re/memory.md`):
      `0x800A3588..0x800A3758` (464 B) and `0x800BB054..0x800BB8C4` (2,160 B) = **2,624 B verified FREE**;
      `0x800C65D8..0x800C69FC`, `0x800C701D..0x800C8088`, and `0x80110000..0x80157FFF` (`malloc3` heap) = **NOT FREE**.
  - Phase 3 (2026-12-30): `tools/disc.py` unpacks and rewrites `CDIMG.BIN` and `SLPS_019.16` at fixed LBAs,
    regenerating Mode 2 Form 1 EDC and P/Q parity on all 13,629 sectors. `tools/build.py` produced
    `build/airs_en.bin` (727,466,544 bytes, SHA-1 `c7a5704df2d0ff3ea3dbc890204d0bf3ef8183d3`).
    `python -X utf8 tools/check.py --compression` passed all 14 tests including full disc comparison,
    changed-sector parity and LZSS script/table/graphics roundtrips. Normal checks include disc identity
    and omit the two slow compression tests.
  - Phase 4 (2026-12-30): extracted 42 JSON files to `script/` and both source maps to `tbl/`.
    `python -X utf8 tools/check.py` passed 17 tests including full original-range coverage and byte
    roundtrips (2,532 dialogue streams, 23,090 dialogue entries, 1,468 fixed rows across 55,612 bytes).
    `python -X utf8 tools/extract.py --check` also passed on its own. See `docs/re/text.md` for layout,
    newly mapped character/NPC/team/category names, retirement label and corrected battle strides.
- **Next:** phase 5 (Engine spike and marker build).
  - Compare the font options in `docs/re/font.md`, render ID markers, cold boot and measure all text
    groups for the width gate. Retain the identity test. Use each bank's exclusive `limit` to avoid
    overwriting town map data. Skip data rows and preserve inline tokens, blank cells and fixed headers.
  - Inspect the original `[name:￥]` operand in `sky1_210_0014`, keyboard sprite F8, runtime card-title
    fields and remaining short or code-built labels. Confirm actual usage of the character/test table.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (scripted input works); Redump hash comparison; FMV audio
  tracks (`ALLMOV.STR`, `S1..S6_2`) for spoken Japanese (check in Phase 6).
- **Waiting on the user:** nothing.
