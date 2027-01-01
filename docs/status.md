# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Published 2027-01-01:** https://github.com/mtlgames/airs-the-en/releases/tag/v1.0 (repo now public). `build/`, emulator
  downloads and most of `work/` were cleaned afterwards: refetch with `fetch_emu.py` (names in AGENTS.md), then rebuild.
  Playtest memory cards and recon scripts are kept in `work/states/pre_clean/`. **Next:** player bug reports.
- **Phase:** 9. Release (complete). Final v1.0 build `build/airs_en.bin` (727,466,544 B, CRC32 `DF589CF6`, SHA-1
  `622d34ace7dc9774ad6dc32919fce3588f9ba4ab`) passed `python -X utf8 tools/release.py --version 1.0 --force`. The visual tour
  was **waived, not rerun** (D18): its 26 sheets show build `d48110a7`. Packaged as `release/TheAirs_EN_v1.0.zip`
  (`68,287,622` B, SHA-1 `75416dad3781ac628435fdcda2b256bd1990ce80`; contains `TheAirs_EN_v1.0.xdelta` SHA-1
  `610e5d4c707d6d887cfae8003eed846b41efbb60` + filled `README.md`).
- **Font fix (2027-01-01), the only change since `d48110a7`:** user report: `i` and `l` looked bold in dialogue.
  `I T Y i j l ! ' + |` in `tools/latin.py` had 2 px stems; now 1 px like the rest (`test_letter_stems_are_one_pixel`).
  6 cold-boot scenes viewed; page screenshot 02 retaken (04 came out identical).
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
    - Built optimal DP LZSS compressor + 1,552 B split ring-buffer preset dictionary (`tools/lzss.py`, `tools/asm/engine_exe.asm`:
      352 B in Cave 1 `0x800A3588` + 1,200 B at `0x800AD438..0x800AD8E7` freed by repacking EXE `0x9B424..0x9E0E8` with 3
      `lui/addiu $a0` pointer updates), fitting all 25 dialogue banks, `calendar_events`, and `news` (16,201/16,384 B) in
      place with zero container relocation.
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
    - Full production build `build/airs_en.bin` SHA-1 `1aa3078102f8dca2cfa0de38dd4905d4d1a9f9d9` (2026-12-31, 118,151 movie
      sectors, 528 narrow strips); cold-boot `--smoke` passes; Phase 7 review round 1 & round 2 findings fixed and verified
      cold-boot in PCSX-Redux:
      - `tools/fit.py` reserves worst-case runtime widths (`[cmd:15]` = 12 cols, `[cmd:08]` = 20 cols) with `tests/test_fit.py`
        coverage; `script/res.json` `res_001` fixed and verified live (`bounty_info`).
      - Extracted, translated, reviewed (`claude:claude-sonnet-5-6`, `63_25_system_text_and_menus_2` `ok`, 0 Critical/Important),
        and repacked all 22 populated `0x9B6B0` calendar event descriptions (`script/calendar_events.json`, 41 × 84 B,
        `26×3` native bitmap font + `cal_char_hook` at `0x80023BB0` mapping `, ' "` to `status.png` `0xF133..0xF135`); added
        zero-leftover-JP check in `tests/test_insert.py` and cold-boot scene `menu_calendar_event` (verified live in
        `work/states/menu_calendar_event.png`).
      - Hardcoded EXE sprite-record labels patched in `tools/insert.py` and surveyed in `docs/re/graphics.md`: main menu
        `バイブレーション` -> `Vibration` (`0x9E4A8`, verified live on `menu_root`), calendar left-panel header `WのM` ->
        `W mo.` (`0x9A8F8`/`0x9A8FC`/`0x9AA98`, verified live on `menu_calendar` and `menu_calendar_event`), occupied save-slot
        `の月` -> `" mo."` (`0x13604`/`0x13614`, verified live on `title_load` with `work/saves/base.mcd`: `W mo.`), and
        race-results checkpoint names (`0x99F38..0x9A15F` -> `South Island`, `Biara`, `Yapunya`, `Roppand`, `Welcand`).
      - Name Entry defaults to the ABC tab (`0x34668`/`0x34718`, D14, verified live on `name_entry`), keeping L1 access to
        Hiragana and Katakana.
      - Reviewer change recorded as `D13` in `docs/decisions.md` (marking `D8` replaced); `C462800_3B4C` (`script/news.json`)
        tightened to `"One man says his late wife was aboard, others that it's a mirage..."`; chapters
        `62_25_system_text_and_menus_1` and `63_25_system_text_and_menus_2` re-reviewed with `claude:claude-sonnet-5-6`
        (`ok`, 0 Critical/Important) and verdicts recorded.
      - Diagnosed Phase 2 `--sav-route "2030 -;6 circle;340 -;6 circle;850 -"` save-case failure on EN: a 1-frame boot-read
        shift (`f=1173->1174`) flips 30fps tick parity against Load's 6-frame memory-card polling window at `f=2380..2381`.
        Updated `AGENTS.md` to `--sav-route "2030 -;6 circle;800 -;6 circle;850 -"`, verified **47/47 ok** (44 scenes + 3/3
        saves on EN, and 3/3 saves on original JP disc); flagged `docs/status.json` Phase 2 `check` update as `BLOCKING`
        (D15) per `status.json`'s `_rules`.
      - Added `test_untouched_original_streams_unchanged_with_preset`, `test_sprite_record_patches` (including Name Entry
        ABC), and calendar zero-leftover-JP checks to `tests/test_insert.py`.
      - Full Phase 7 check command exits 0 (`11/11` test suites + `batches.py lint` 0 problems across 24,508 entries +
        `29/29` textures + `64/64` story verdicts & 0 unticked polish items).
  - Phase 8 (2026-12-31):
    - Built repeatable 26-sheet cold-boot visual QA tour (`tools/tour.py`) covering every graphics row (`G1..G29`),
      every sprite-record UI patch (`S1..S5`), all 16 towns, all 6 world-map slides (`G24..G29`), Cannonball Race
      Results (`race_table`, verifying `South Island`, `Biara`, `Yapunya`, `Roppand`, `Welcand`, `Checkpoints`), all 6
      subtitled movies (`LOOP`, `S1`, `S3`, `S4`, `S6_1`, `S6_2`) + `ROLE` in PCSX-Redux, all 6 rare battle/race panels
      + all 28 `G7` HUD badges/banners (`hud_g7`), 3 stress saves (`stress_wide.mcd`, `stress_short.mcd`,
      `stress_late.mcd`) with zoomed 2× name/number crops, and zoomed 2× dialogue text-box crops, paired 1:1 against a
      full 26-sheet JP reference tour (`work/qa/tour_jp/`).
    - Wired `build/text.tsv` and `build/strings.tsv` exports into `tools/insert.py`, and built full in-emulator text
      coverage runner (`tools/cover.py` + `tools/debug/cover.lua`) reading directly from the built disc image:
      `textcover.py work/qa/cover build/strings.tsv` passes **`24214/24214` strings shown, 0 waived, 0 failing**.
    - Ran independent read-only visual QA (`vqa.py claude:claude-sonnet-5-6`, brief in `docs/visual-qa-brief.md`) across
      all 26 EN|JP paired sheets, fixed every real defect across two review rounds, re-reviewed all changed story
      chapters (`64/64 ok`, 0 Critical/Important, 0 polish unticked), rebuilt (`build/airs_en.bin` SHA-1
      `397637e9973cd68349dd623ce1e03cf2dd589a0e`), re-toured all 26 sheets, and passed 2-pass visual QA on every updated
      sheet:
      - Fixed 5 dim-ink graphics labels where auto-detect picked shadow `14` over white `15` (`townmenu.tsv` `Save` and
        `Parts`, `town_haiso.tsv` `Panther Company` and `Event Hall`, `town_lafran.tsv` `Party Room`).
      - Cleaned leftover `x=192` kanji pixels on `G7` stat-down badges (`gfx/hud.tsv`: `Agile`, `Skill`, `Will`, `Wake`).
      - Fixed battle panel collisions and sizing (`gfx/status.tsv` + `script/battle.json` + `tools/strips.py`): `Got Air:`,
        `Got Item:`, `EXP:` right-aligned, native 8×16 `LEVEL UP !!` spacing, `New God Skill:` inside `24×16` `sid 297`,
        and `size=tall` `No more room left! / Got none.` in `inventory_full`.
      - Right-aligned `tabs_right` (`ABC R1`, `Hiragana R1`) directly against the blinking `▶` arrow in `tools/strips.py`.
      - Centered `Roppand` (`gfx/map_50.tsv`), updated `work/saves/base.mcd` names to English (`Tigaro`/`Airan`/`Picky`/
        `Tapler`), fixed `town05` start-time wrap to glossary `AM 11:00` without orphan lines, fixed `town00` `..Say` ->
        `...Say` and orphan wraps (`town00_100_0266`, `town00_131_0396`, `town05_107_004C`, `item_descs` Flute of Happiness).
    - Verified cold-boot `--smoke`, `freeze.py` (`44/44` states respond), `inkbox.py` (museum, race_table, title all
      within 1–2 px), `ocr_jp.py` backstop (0 real leftover Japanese graphics), game-written PS1 memory-card title
      (`AIRS       Slot01 1/01 am00:00C1`), and `tools/check.py` (`11/11` test suites + `batches.py lint` 0 problems).
  - Phase 9 (2027-01-01):
    - Ran 7 independent agent playtester sessions (`docs/playtester-brief.md`, `work/playtest/pt_01_intro`..`pt_07_shops_town`)
      covering Title/Option/Key Config, `S1.STR` prologue, Name Entry (ABC default, L1/R1 tab switching, Random/Default,
      live dialogue name tokens), Welcand, Haiso Hills (Dock, Town Map, Shopping Mall, Casino, Park, Panther Company),
      Load/Save (writing & reloading Slot 2), Main Menu (`Items`, `Info`, `Calendar`, `Status`/`Tapler Spec`, `Vibration`),
      `Mod` remodeling, 3D Sky Flight (`Low`/`Mid`/`High`), NPC sky encounters, continent landing prompt, South Island,
      Starsia, and Museum (`75 craft` 3D viewer).
    - Filed all 10 playtest items in `docs/bugs.md` and fixed every real bug on final build `d48110a70a5c5996c394d9fe43728944a481e15a`
      (every item ticked in `docs/bugs.md`):
      - Fixed Sky Flight continent landing prompt (`Laする` / `Laしない` -> crisp `Land` / `Don't land`): redrew `status.tsv`
        `(408,64,24x16)` and `(320,0,48x16)`, cleared the 5 hardcoded `(u,v)` Japanese suffix tiles at `0x80012E98`, and
        hooked `0x8005331C -> land_opt2` in `tools/asm/engine_exe.asm` (swept all `0x7F4B` sites in `SLPS_019.16`, confirmed
        unique; verified live cold-boot in `work/qa/p9_probe/verify_land2/f003620.png`).
      - Fixed Haiso Hills Shopping Mall menu & swept all 14 `town_*.tsv` textures: left-aligned all 25 indoor menu sprites
        that were left-aligned in the original textures (`Earth Shop`, `Fortune-Teller`, `Race Center`, `Music Shop`,
        `VIP Room`, `Hidden Room`, `My Room`), and widened `Dark Shop` (`sid 168`) to 1-line `44×16` at `townmenu` `(160,32)`,
        eliminating stacked `Dark\nShop` and the `Board` `B` bleed (verified live in `work/qa/p9_probe/verify_mall3/f003340.png`).
      - Fixed 22 dialogue lines in `script/sky0.json` and `script/town01.json` (tightened Raoul/Airan's flight memo &
        Damit's dock intro to eliminate mid-sentence page breaks, fixed `..Ohh` -> `...Ohh` and all 15 other two-dot
        ellipses in `sky0`/`town01`, changed `stocktaking` -> `inventory`); re-reviewed all 4 changed story chapters via
        `claude:claude-sonnet-5-6` (`64/64 ok`, 0 Critical/Important).
    - Re-ran the full 26-sheet cold-boot QA tour (`tools/tour.py --jobs 4`) on `d48110a7`, ran 2-pass visual QA
      (`vqa.py claude:claude-sonnet-5-6 --passes 2`) on the 1 changed sheet (`07_save_and_bounty`: `ok`, 0 issues), and
      verified `qa_gate.py check` passes on both `work/qa/manifest.tsv` (26/26) and `work/qa/story/manifest.tsv` (64/64)
      with `0 scenes to re-tour`.
    - Updated `docs/boxes.tsv` + `export_text_and_strings` in `tools/insert.py` (`boxes.py` 0 problems on both `build/text.tsv`
      and `work/qa/marker/text.tsv`), added `docs/jp_kept.txt`, `tools/jp_check.py`, `tools/debug_off.py`, `tools/release.py`,
      `docs/release/README.md`, updated `README.md` with full base ROM hashes, and committed 4 inspected project-page
      screenshots (`docs/screenshots/01-title.png`..`04-menu.png`).
    - Applied D16 (`MAX_CARRY_MB = 96` in `tools/release.py`) and passed full `python -X utf8 tools/release.py --version 1.0 --force`:
      built `release/TheAirs_EN_v1.0.xdelta` (`68,283,768` B, SHA-1 `39884b6b35a45429b44522397a483a3ceb057b10`) and
      `release/TheAirs_EN_v1.0.zip` (`68,287,615` B, SHA-1 `e72acc56344863116f56f58d6834c6362cdf318e`), verified byte-exact
      clean re-apply, `patchaudit.py` (`0.0 MB` verbatim, `85.5 MB` carried <= `96 MB`), and zip contents (`TheAirs_EN_v1.0.xdelta`
      + filled `README.md`).
- **Next:** ready for the owner to review and publish `release/TheAirs_EN_v1.0.zip` (never published by agent per D9).
- **Open bugs:** none.
- **Not verified:** retail use of the character/test table (tested via NPC pointer), console card
  manager display, every story branch, keyboard input in the PCSX-Redux window, and Redump hash comparison.
- **Waiting on the user:**
  - **ANSWERED 2027-01-01** (D16): the owner approved the larger patch for this game only. Set `MAX_CARRY_MB = 96` in `tools/release.py` with a comment naming D16, keep the English movie subtitles, and finish phase 9. Do not publish. Was: `tools/release.py --version 1.0` passed every gate through `patch` and `re-apply` on final build
    `d48110a70a5c5996c394d9fe43728944a481e15a` and stopped only at `patchaudit.py`: `TheAirs_EN_v1.0.xdelta` (65.1 MB)
    carries **0.0 MB** original data verbatim and **85.5 MB** (`89,649,297 B`) of its own (`39.8 MB /ALLMOV.STR`,
    `10.1 MB /S6_2.STR`, `9.5 MB /S777.STR`, `9.5 MB /S6_1.STR`, `7.6 MB /S1.STR`, `4.3 MB /LOOP.STR`, `2.2 MB /CDIMG.BIN`,
    `1.5 MB /S3.STR`, `~1.0 MB /S4.STR`), over the default `MAX_CARRY_MB = 16`. This comes solely from `tools/movies.py`
    replacing burned-in Japanese subtitles and cleaning the moving logo (D11/D12) across 118,151 sectors of 6 STR movies
    including the disc's built-in duplicate copies `ALLMOV.STR` and `S777.STR` (`31.5 MB` is Mode 2 Form 1 EDC/ECC parity
    alone + `~52 MB` re-encoded English subtitle/logo macroblocks; untouched video macroblocks keep their exact bits).
    Approve raising `MAX_CARRY_MB` from `16` to `96` in `tools/release.py` (or prefer dropping burned-in movie subtitles /
    switching to runtime subtitles)?
  - **ANSWERED 2026-12-31** (D15): approved for the owner by MTL Bot; the `check` in `docs/status.json` now uses the 800-frame route. Was: Phase 2's passed `check` in `docs/status.json` uses `--sav-route "2030 -;6 circle;340 -;6 circle;850 -"`,
    which passes 3/3 on the original JP disc but fails 0/3 on the built EN disc because a 1-frame boot-read shift
    (`f=1173 -> f=1174`) aligns the second press (`f=2380..2381`) against Load's 6-frame memory-card polling gap.
    `--sav-route "2030 -;6 circle;800 -;6 circle;850 -"` passes 3/3 on both discs (and `AGENTS.md` is updated). Approve
    editing Phase 2's `check` in `docs/status.json` to that route?
  - Non-blocking (defaults in use):
    - D11: the opening movie's Japanese title art stays, with English captions under it. Redraw the art instead?
    - D10: remarks on the 13-year-olds' bodies and the groping gags are toned down. Keep it so?
    - D14: Name Entry now opens on the ABC tab (L1 still switches to Hiragana/Katakana). Keep it so?
