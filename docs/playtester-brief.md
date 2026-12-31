# Playtester brief - The Airs (PS1, SLPS-01916)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (`build/airs_en.cue`), a session dir of your own (`work/playtest/<name>`), and a goal. Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` (taken on the same build) to start near the scene.
- Turn budget (default 60 calls). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for binding names and terms.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom build/airs_en.cue --bios tools/bios/scph5500.bin --wait 2050
python -X utf8 tools/skill.py play.py SESSION circle                                # confirm, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 90 --every 30
python -X utf8 tools/skill.py play.py SESSION --back 2                              # undo 2 steps
```
Each call prints one PNG path (or contact sheets when `--every` is used). Read that PNG with your file-read tool, then
decide the next press. Never read a PNG in the same batch of tool calls as the command that makes it.

- **One to four presses per call.** Batch presses only on a screen you understand (advancing dialogue or moving down a
  known menu); on a new screen, press once and look.
- **Typed text:** if a dialogue box is still filling, call again with `--wait 60` (or press `circle` once if it finishes
  the line). Check the next shot before advancing.
- **Long dialogue and cutscenes:** batch `circle` presses with `--gap 120 --every 40` so every page appears on a sheet;
  read every sheet returned. Do not over-batch past the end of a cutscene into a choice prompt or menu!
- **--back** reuses step numbers and overwrites that step's shot: note an issue in `SESSION/report.md` before undoing.
- **Stuck** (same screen 3 calls in a row after different inputs): try `cross`, `triangle`, `start`, then `--back`.

## Watch for (each shot)
- Japanese left on screen (except the standing non-bugs below); garbage or missing glyphs; text clipped by or spilling
  out of its box; a line cut mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing, broken name tokens after Name Entry.

## Standing non-bugs (do not file as issues)
- **Opening movie (`LOOP.STR`)** (D11): original Japanese title cards/flashing words stay as art over the footage, with
  English captions in the black bar underneath.
- **Name Entry Hiragana/Katakana tabs** (D14): opens on ABC tab; pressing L1 switches to Hiragana/Katakana keyboard grids
  (Japanese keyboard letters are intentional; tabs and legend `○SELECT ×DELETE △DEFAULT □RANDOM START:OK` are English).
- **Name Entry tokens in dialogue**: custom or default names (`Tigaro`, `Airan`, `Picky`, `Tapler`) render at 1 full-width
  BIOS cell per character in dialogue boxes (by design so Hiragana/Katakana/ABC names all render cleanly).
- **Upgraded/tuned part suffix (`+`)**: `+` (e.g., `Tiny Shell+`) is the English equivalent of the original `改` suffix.
- **Museum `Coming Soon` placeholders**: original game behavior for locked entries.
- **Original English help-bar art** on Status (`○NEXT STATUS ×MAIN MENU / ↑↓GODSKILL COMMAND SCROLL`).

## Genre notes - The Airs (PS1)
- **Controls (Japanese PS1 layout):**
  - `circle`: Confirm / Talk / Advance dialogue / Choose menu item.
  - `cross`: Cancel / Back out of menu.
  - `triangle`: Open Main Menu (from Town Dock or Town Map).
  - `start`: Skip FMV movies (`LOOP.STR`, `S1.STR`, etc.) or confirm Name Entry (`START:OK`).
  - `dpad` (`up`/`down`/`left`/`right`): Move menu cursor / fly skycraft / move town map pointer.
  - `l1` / `r1`: Switch Name Entry tabs (ABC / Hiragana / Katakana) or toggle Option/Vibration.
- **Boot timing:** Cold boot takes ~2030 frames to reach the Title Screen (or press `start` around frame 400-1800 to skip
  the opening `LOOP.STR` attract movie). With a memory card holding a save, Title opens on `Load`; press `up` for `New Game`.
- **Main Menu (triangle from town):** `Items`, `News`, `Calendar` (once unlocked), `Status` (`circle` cycles Tigaro ->
  Airan -> Picky -> Tapler Total Spec), `Vibration` (R1/R2 toggle).
- **Town loop:** Every town opens at the Dock/facility menu (`Talk`, `Bounty Info`, `Buy`/`Sell`/`Tune`, `Exit` to Town Map,
  `Take Off` to Sky Flight, `Save`, `Alarm Clock`, `Race Ranking`, etc. depending on town). Exit to Town Map to walk/select
  locations around town.
- **Sky Flight & Battle:** Taking off enters 3D Sky Flight (`sky_0`..`sky_6`); flying forward triggers random sky-fish
  encounters (battles: `circle` to choose attacks/God Skills, `up`/`down` to pick command).

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.sstate`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: `blocker` (freeze, can't progress), `text` (Japanese, overflow, garbage,
wrong name), `wording` (reads badly, misleading).
### Notes
Controls and screens learned, for the next playtester.
