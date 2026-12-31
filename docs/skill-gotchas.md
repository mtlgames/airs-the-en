# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- platform-ps1.md: `dumpsxiso` 2.30 segfaults (exit 139, empty layout.xml) on The Airs after extracting the last file, and a `| tail` hides the crash: check the exit code and the layout.xml size.
- emulator-qa.md: `emu.py --selfcheck` on a busy machine queues for a slot without a time limit; run it in the background with a log file, never in the foreground.
- pipeline.md §Extract: 8-byte sprite names can go through a buffer copy instead of the sprite writer. Searching every occurrence of アイラン found 16 town pointers missed by the draw-call survey.
- platform-ps1.md: The Airs town entries end with an opcode-2 map stream. Bound dialogue by its sector offset, not the end of the CDIMG entry.
- pipeline.md §Extract: scan the small rodata area before PS1 code too. Three 24-sprite save labels at EXE +F44 were copied to the stack before drawing.
- emulator-qa.md: PCSX-Redux can show the last submitted sprite packets after the task has cleared its RAM slots. Sample the draw interval as well as the screenshot frame.
- platform-ps1.md: the memory-card title writer can overwrite just the low byte of SJIS digits and build the month suffix from MIPS immediates. Inspect a card written by the build.
- graphics.md: auto-detecting ink color by commonest non-zero pixel index picks the drop shadow instead of white whenever shadow pixels outnumber foreground pixels by even 1 (e.g. `Save` and `Parts` in `townmenu.tsv`, `Panther Company`/`Event Hall`/`Party Room`); set `ink=` explicitly and sweep all 4bpp sheets for dim-ink hits.
- emulator-qa.md: Phase 5 debug probes that place a MIPS trampoline in a free code cave (`boxprobe.lua` at `0x800A3588`) break once Phase 7 claims that cave for engine hooks; move the trampoline to a verified-free tail (`0x801D3680`) and initialize `POLY_FT4` RGB to `0x80,0x80,0x80` when spawning unused sprite slots.
