# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- platform-ps1.md: `dumpsxiso` 2.30 segfaults (exit 139, empty layout.xml) on The Airs after extracting the last file, and a `| tail` hides the crash: check the exit code and the layout.xml size.
- emulator-qa.md: `emu.py --selfcheck` on a busy machine queues for a slot without a time limit; run it in the background with a log file, never in the foreground.
- pipeline.md §Extract: 8-byte sprite names can go through a buffer copy instead of the sprite writer. Searching every occurrence of アイラン found 16 town pointers missed by the draw-call survey.
- platform-ps1.md: The Airs town entries end with an opcode-2 map stream. Bound dialogue by its sector offset, not the end of the CDIMG entry.
