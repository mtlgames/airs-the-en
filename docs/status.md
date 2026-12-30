# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started; phase 0 finished 2026-12-30). Last build: an unpatched copy of the dump.
- **Done:**
  - Phase 0: template filled in, dump pinned in `rom.sha1`, pre-commit hook rejects a failing test, guard hook blocks
    `sed -i` in the session, PCSX-Redux QA fork + SCPH-5500 BIOS + mkpsxiso, armips, xdelta3 fetched into `tools/`.
  - Emulator selfcheck passes on the original (boot, input, Lua). `tools/routes/boot.txt` ends on the title menu
    (New Game / Load / Option).
  - Disc layout and a few leads for the text search: `docs/re/disc.md`.
- **Next:** phase 1. Start from the leads in `docs/re/disc.md`: find CDIMG.BIN's file table (probably in the EXE), then the
  text encoding. A known on-screen string to search for: the Load screen without a save (title, Load) says
  `エアーズのデータ、ないみたい・・・`. No earlier patch has been searched for yet.
- **Open bugs:** none.
- **Not verified:** keyboard input in the PCSX-Redux window (needs the window in front, unattended run; scripted input
  works). The dump's hash wasn't compared with Redump.
- **Waiting on the user:** nothing.
