# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator (next). Phase 7 is done. The default build (`tools/build.py`) now produces the full
  English disc (`build/airs_en.bin` + `.cue`) with script, fixed tables, narrow proportional strips, redrawn textures,
  widened cutouts, Name Entry legend, and English-subtitled movies.
- **Translation workflow:** `tools/batches.py` (split/check/merge/fix/lint) over `tools/corpus.py` (translator form of the
  script), `tools/form.py` (staging codes and speaker labels taken out), `tools/fit.py` (English into the 16-cell, 4-row box,
  extra pages by itself) and `tools/insert.py` (bank sizes). Reference docs: `docs/translator-brief.md`,
  `docs/style-reference.md`, `docs/synopsis.md` + `docs/synopsis/`, `glossary.md`, speaker labels `tbl/speakers.tsv`. After any
  text change: `lint`, `chapters`, `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, then
  `tools/review.py story` for each chapter that lost its verdict.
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
  - Phase 5 (2026-12-30): `python -X utf8 tools/marker_gate.py` exited 0. All 27 emulator runs
    passed smoke, 35 measured layouts passed boxes.py, and the game wrote a checked scratch-card
    title. Pixel tests passed for all 95 printable ASCII glyphs, name spacing and three pages.
    `build/airs_en.bin` at 19:22 Sydney SHA-1 `d40056842bb733d930d75ae24651b0625c2c4409`.
    Plain build still produces the original. Use `--marker` for this diagnostic disc.
    `python -X utf8 tools/check.py` passed 21 tests including identity and 55,684 fixed bytes.
    Three new save-slot strings and 14 runtime-only NPC placeholders bring the editable corpus
    to 24,487 IDs in 43 JSON files. See `work/qa/marker/text.tsv`, `banks.tsv` and `shots/`.
  - Phase 6 (2026-12-30): 24,486 entries in English, `batches.py lint` 0 problems. Codex reviewed every batch and all 64
    story chapters; every Critical and Important is applied and each chapter has a current `ok`. All 29 textures
    are drawn in English (`gfx/*.tsv`, `tools/gfx.py`). The phase-1 survey missed Japanese text burned into six movies: replaced
    by `tools/movies.py` from `tbl/movies.tsv` (`docs/re/movies.md`), opening and prologue watched in the emulator.
    After the harness review: default craft name `Tapler Jr` / `Tigaro Jr` in six slots (`tools/names.py`, `docs/re/font.md`), stray
    speaker labels handled in `tools/form.py`, opening captions no longer overlap, repeats with their own wording are reviewed too.
    After the second one (2026-12-31): the last flashing word of the opening is captioned ("Breeding"), the small `エアーズ` is
    painted out of the moving logo (`gfx/movies/`), town signs follow the glossary (`tools/gfx.py render` and `tests/test_gfx.py`
    check it) and carry full names, four missed reviewer notes are in `docs/polish.md`.
  - Phase 7 (2026-12-31):
    - Resolved and ticked all 347 items in `docs/polish.md`, re-reviewed every changed chapter with `claude:claude-sonnet-5-6`
      (`tools/review.py`), applied the 6 remaining Critical/Important findings, and verified `qa_gate.py check` exits 0
      (64/64 story sheets ok, 0 polish lines unticked).
    - Built optimal DP LZSS compressor + 1,744 B split ring-buffer preset dictionary (`tools/lzss.py`, `tools/asm/engine_exe.asm`:
      352 B in Cave 1 `0x800A3588` + 1,392 B at `0x800AD378..0x800AD8E7` freed by repacking EXE `0x9B424..0x9E0E8` with 3
      `lui/addiu $a0` pointer updates), fitting all 25 dialogue banks and `news` (16,195/16,384 B) in place with zero
      container relocation.
    - Built the narrow proportional bitmap-text strip engine (`tools/strips.py`, `tools/asm/engine_ram.asm`): encodes all
      521 unique strings across 15 bitmap tables as 2-byte `[marker, id_lo]` tokens (`0xF9, 0xFA, 0xB6`), unpacked at boot
      from `CDIMG entry[1]+0x20E00` (`0x80198E00`) into verified-free RAM `0x801D1000..0x801D36FF` + 16-slot VRAM cache at
      `0x801D3700`, with 16 verified-free `80×15` VRAM slots (`tpage 0x07/0x09/0x0A/0x1F`), sprite left-align shift hook,
      4 `MoveImage`-bypass hooks (`npc`, `categories`, `teams1`, `teams2`), and FMV cache reset.
    - Widened 4 graphics cutouts in `0x800A3758` per D4 (`Hardness` sprite 244, `Luck` 252, `Count` 360, `Checkpoints` 625)
      and translated the 37-record 8×8 Name Entry button legend at `0x800C1CA8` (`○SELECT`, `×DELETE`, `△DEFAULT`,
      `□RANDOM`, `START:OK`).
    - Rewrote `tools/insert.py` + `tools/build.py` (full English default build + `movies.install`, `--marker`, `--orig`,
      `--no-movies`), upgraded `tools/check.py` to run `batches.py lint`, and added `tests/test_insert.py` (`romdiff.py
      --writes` on both `SLPS_019.16` and `CDIMG.BIN`, hook branch-target safety, repointed LZSS/preset decompression, and
      zero leftover Japanese across all 2,532 scripts).
    - Full production build `build/airs_en.bin` SHA-1 `771a919067d3ce71ebd3c864109aaef5188b4add` (2026-12-31, 118,151 movie
      sectors, 528 narrow strips); cold-boot `--smoke` passes; Phase 7 review findings fixed and verified cold-boot in
      PCSX-Redux:
      - `tools/fit.py` reserves worst-case runtime widths (`[cmd:15]` = 12 cols, `[cmd:08]` = 20 cols) with `tests/test_fit.py`
        coverage; `script/res.json` `res_001` fixed and verified live (`bounty_info`).
      - Hardcoded EXE sprite-record labels patched in `tools/insert.py` and surveyed in `docs/re/graphics.md`: main menu
        `バイブレーション` -> `Vibration` (`0x9E4A8`, verified live on `menu_root`), calendar left-panel header `WのM` ->
        `W mo.` (`0x9A8F8`/`0x9A8FC`/`0x9AA98`, verified live on `menu_calendar`), occupied save-slot `の月` -> `mo.`
        (`0x13604`/`0x13614`, verified live on `title_load` with `work/saves/base.mcd`), and race-results checkpoint names
        (`0x99F38..0x9A15F` -> `South Island`, `Biara`, `Yapunya`, `Roppand`, `Welcand`).
      - Reviewer change recorded as `D13` in `docs/decisions.md` (marking `D8` replaced); `C462800_3B4C` (`script/news.json`)
        fixed to preserve rumor framing; chapter `62_25_system_text_and_menus_1` re-reviewed with `claude:claude-sonnet-5-6`
        (`ok`, 0 Critical/Important) and verdict recorded.
      - Added `test_untouched_original_streams_unchanged_with_preset` and `test_sprite_record_patches` to `tests/test_insert.py`.
      - Full Phase 7 check command exits 0 (`11/11` test suites + `batches.py lint` 0 problems + `29/29` textures + `64/64`
        story verdicts & 0 unticked polish items).
- **Next:** phase 8 (QA in the emulator).
  - Regenerate cold-boot savestates and capture the full visual QA contact sheets across all 43 scenes + save cases +
    text coverage sweep (`strview.py` / `textcover.py`) on `build/airs_en.cue`.
  - Run visual-qa review across all contact sheets (`qa_gate.py check work/qa/manifest.tsv work/qa/verdicts`) and playtest
    checks including `S3`/`S4`/`S6_1`/`S6_2` movies, battle HUD/labels (`OFFICIAL REPAIR DONE!!`, 32×32 battle status
    words), race results screen, memory-card save/load roundtrip, and 16-slot VRAM strip cache across towns/sky/battle/world map.
  - Extract and translate newly discovered `0x9B6B0` calendar event descriptions (41 × 84 B, 22 populated rows of 1-byte
    bitmap font, documented in `docs/re/text.md`).
- **Open bugs:** none.
- **Not verified:** retail use of the character/test table (tested via NPC pointer), console card
  manager display, every story branch, keyboard input in the PCSX-Redux window, Redump hash comparison, the
  movies S3, S4, S6_1 and S6_2 with English subtitles in the emulator (only decoded with ffmpeg so far).
- **Waiting on the user** (not blocking, defaults in use):
  - D11: the opening movie's Japanese title art stays, with English captions under it. Redraw the art instead?
  - D10: remarks on the 13-year-olds' bodies and the groping gags are toned down. Keep it so?
