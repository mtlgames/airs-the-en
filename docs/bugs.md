# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-31 playtest - airs_en.cue sha1 bf94cd55a4b4
Evidence: `work/playtest/pt_01_intro-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: original game cursor offset — verified identical in `work/qa/tour_jp/_runs/dialogue_choice/final.png`, where the pointing hand tip touches the first glyph cell) step 0020 - text - Classroom dialogue choice prompt - Pointing hand cursor completely covers the opening single quote `'` of the highlighted first choice (minor layout overlap from half-width `'` sitting at the left edge of the cell under the cursor tip) - `'Sure.'` / `'No way.'`

## 2026-12-31 playtest - airs_en.cue sha1 bf94cd55a4b4
Evidence: `work/playtest/pt_03_sky_battle-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: warp-only artifact — `warp.lua` `SCENE='sky_0'` bypassed New Game/Load so dialogue name buffer `0x800E06F8` stayed empty; `sky0_160_0658` holds `{hero}` and renders `Tigaro` cleanly after real Name Entry in `pt_01_intro` and real Load in `pt_02_haiso`) step 0011 - text - Sky Flight (Airan's nav explanation) - Missing/empty hero name token between comma and question mark ("Got that, ?") even though `Tigaro` is set in RAM (verified on Main Menu at step 0016) - "Got that, ? When it goes blinky-blink, follow the marker up or down, then look aaaall the way around!"
- [x] (waived: warp-only artifact — same `warp.lua` `SCENE='sky_0'` empty dialogue name buffer; `sky0_113_0E38` holds `{hero}` and renders cleanly in real play) step 0026 - text - Sky Flight (Koyomit encounter wrap-up) - Missing/empty hero name token between comma and question mark ("Pleeease, ?") even though `Tigaro` is set in RAM (verified on Main Menu at step 0016) - "Awww, I want one toooo... Pleeease, ?"
- [x] (fixed in d48110a7 — tightened `sky0_160_03A0` to 1 page and split `sky0_160_0414` cleanly at a sentence period; re-reviewed `ok` in story pass) step 0006 - text - Sky Flight (Raoul's Continent Navigation System memo) - Two consecutive yellow memo pages end mid-sentence due to 4-line auto-pagination ("on the" / "shall be") - "When a continent or floating object is present near the craft in flight, the pointer indicating said craft on the" / "Furthermore, should there be a difference in altitude from said object, an arrow in three stages, up or down, shall be"
- [x] (fixed in d48110a7 — tightened `sky0_160_0566` to 1 page; re-reviewed `ok` in story pass) step 0008 - text - Sky Flight (Airan's nav explanation) - Page ends mid-sentence ("so we just climb or" -> "dive the way the marker points.") due to 4-line auto-pagination - "And if that "something" is higher or lower than our skycraft, a triangle marker shows up, so we just climb or"
- [x] (fixed in d48110a7 — tightened `sky0_160_06C4` to break cleanly at period; re-reviewed `ok` in story pass) step 0013 - text - Sky Flight (Airan's tutorial wrap-up) - Page ends mid-sentence ("and") right up against the blinking advance icon due to 4-line auto-pagination - "Okay, I'll put it with the rest of our info for now, so when you want to see it, open the menu with the <Triangle button> and"
- [x] (fixed in d48110a7 — fixed `sky0_128_013A` `..Ohh` -> `...Ohh` plus all 15 other two-dot ellipses in `sky0.json` and `town01.json`; re-reviewed `ok`) step 0023-0040 - text - Sky Flight (shared random-encounter intro) - Two-dot ellipsis ("..Ohh") instead of three-dot ellipsis ("...") on Airan's shared sky-encounter intro line (seen at steps 0023, 0027, 0031, 0034, 0040) - "..Ohh, who is it NOW? Who's got the nerve to butt in on our lovely flying date!!"

## 2026-12-31 playtest - airs_en.cue sha1 bf94cd55a4b4
Evidence: `work/playtest/pt_07_shops_town-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in d48110a7 — swept all 14 `town_*.tsv` textures and left-aligned all 25 indoor menu sprites matching original `lp=1`, and widened `Dark Shop` sid 168 to 1-line 44x16 at `townmenu` 160,32 removing the `Board` `B` bleed; verified live in `work/qa/p9_probe/verify_mall3/f003340.png`) step 0026 - text - Haiso Hills Shopping Mall menu - `Earth Shop` is noticeably indented to the right compared to `Talk`, `Body Shop`, and `Exit` (leaving a blank gap after the pointing-hand cursor), and `Dark Shop B` renders as stacked half-height two-line text `Dark` over `Shop` with a wide gap before a full-height `B` (also visible at steps 0027, 0031, 0033) - `Earth Shop` / `Dark` / `Shop    B`
- [x] (fixed in d48110a7 — tightened `town01_122_00F6` to fit on 1 page under `Damit`, verified live in `work/qa/p9_probe/verify_town01_text/scr_01_0122_p01.png`; also updated `town01_210_02DA` `stocktaking` -> `inventory`) step 0002-0003 - text - Haiso Hills Dock (Damit dialogue) - Page 1 ends mid-sentence at a comma ("skycraft searched,") and continues on page 2 ("to make sure there's nothing suspicious about you lot.") - "Sorry, but we're having your skycraft searched," / "to make sure there's nothing suspicious about you lot."

## 2026-12-31 playtest - airs_en.cue sha1 bf94cd55a4b4
Evidence: `work/playtest/pt_06_battle-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in d48110a7 — redrew `status.tsv` `Land` at `408,64,24x16` + `Don't land` at `320,0,48x16`, cleared `0x80012E98` hardcoded `する`/`しない` UV table, hooked `0x8005331C` -> `land_opt2` in `engine_exe.asm`; verified cold-boot live in `work/qa/p9_probe/verify_land2/f003620.png`) step 0033 - text - Sky Flight (continent landing prompt) - Half-translated / untranslated Japanese choices when approaching a floating continent: `着陸` appears truncated to `La` with Japanese `する` / `しない` left untranslated - "Laする" / "Laしない"
