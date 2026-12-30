# The Airs (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`; the skill folder = what `python tools/skill.py` prints). Read it before ROM, text or QA work.

## Commands (run from repo root, Git Bash)
- Build:    `python -X utf8 tools/build.py`        -> build/airs_en.bin + .cue (checks the dump against `rom.sha1` first)
- Marker:   `python -X utf8 tools/marker_gate.py` builds with `--marker`, boots, tours and checks `docs/boxes.tsv`. The plain build still produces the original.
- Check:    `python -X utf8 tools/check.py`  (tests; the pre-commit hook runs this; fresh clone: `git config core.hooksPath tools/hooks`)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/airs_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom build/airs_en.cue --warp tools/debug/warp.lua --out work/states --jobs 4 --sav-cases "work/saves/*.mcd" --sav-route "2030 -;6 circle;340 -;6 circle;850 -" --sav-flag 800EB620=D4` (also `tools/debug/strview.py` for text boxes and `tools/debug/save.py` for `.mcd` edits; never ask the user to play to a scene)
- Release:  `python -X utf8 tools/release.py` (phase 9 adds it: patch + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Airs, The (Japan).bin` + `.cue` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own copy in `tools/pcsx/` (PCSX-Redux QA fork, release `qa-3`, https://github.com/mtlgames/pcsx-redux/releases/tag/qa-3; gitignored). BIOS: `tools/bios/scph5500.bin`. Refetch: skill `fetch_emu.py pcsx psx-bios mkpsxiso armips xdelta3`, one name per call. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (format set in phase 4). Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- `dumpsxiso` 2.30 segfaults on this disc (`docs/re/disc.md`): don't plan the rebuild around mkpsxiso.
- Emulator runs queue machine-wide with other projects: "waiting for a free emulator slot" is a queue, not a hang.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
