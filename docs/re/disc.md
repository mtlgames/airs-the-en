# Disc layout

Single Mode 2/2352 track, 309297 sectors (= the PVD volume size). All files sit in the root directory. **verified** by
walking the PVD and root directory of the dump in `rom.sha1`.

| LBA | Sectors | File | Notes |
|---|---|---|---|
| 23 | 105499 | ALLMOV.STR | movie + XA audio |
| 105522 | 1 | SYSTEM.CNF | boots `SLPS_019.16`, stack 0x801FFF00 |
| 105523 | 14200 | AIRS.XA | XA audio |
| 119723 | 141 | DATA00.BIN | XA-flagged; sector contents not looked at yet |
| 119864 | 16784 | BATTLE.XA | XA audio |
| 136648 | 141 | DATA01.BIN | as DATA00 |
| 136789 | 20403 | S1.STR | movie |
| 157192 | 4684 | S3.STR | movie |
| 161876 | 4368 | S4.STR | movie |
| 166244 | 30474 | S6_1.STR | movie |
| 196718 | 22785 | S6_2.STR | movie |
| 219503 | 29703 | ROLE.STR | movie, **guess**: staff roll (from the name) |
| 249206 | 15697 | LOOP.STR | movie |
| 264903 | 141 | DATA02.BIN | as DATA00 |
| 265044 | 13213 | CDIMG.BIN | 27,060,224 bytes, Form 1: **guess**: the main data archive |
| 278257 | 416 | SLPS_019.16 | PS-X EXE, loads at 0x80010000, entry 0x8008EF74 |
| 278673 | 30474 | S777.STR | movie, same size as S6_1.STR |
| 309147 | 150 | (none) | after the last file; contents not checked |

- `dumpsxiso` 2.30 segfaults (exit 139) while extracting the last file, S777.STR, and leaves `layout.xml` empty, twice
  out of two runs. The other files come out. Cause not found. So the mkpsxiso route has no layout to rebuild from.
- **Plan for phase 3:** patch CDIMG.BIN and the EXE inside a copy of the .bin, at their LBAs, recomputing EDC/ECC for
  each changed Form 1 sector. `tools/build.py` already makes the copy.
