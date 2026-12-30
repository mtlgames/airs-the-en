# Disc layout and archive format (`CDIMG.BIN`)

Single Mode 2/2352 track, 309297 sectors (= the PVD volume size). All files sit in the root directory. **verified** by
walking the PVD and root directory of the dump in `rom.sha1`.

## Prior work

Web searches (2026-12-30) for *The Airs* (`SLPS-01916` / `SLPS_019.16` / `ジ・エアーズ`) confirmed **no prior English
fan translation patch, script dump, or public ROM-hacking tool exists** (not to be confused with Sega Saturn's *Airs
Adventure*, which is an unrelated game). Only Japanese fan wikis/databases exist (character names, Tapler parts).

## Root directory layout

| LBA | Sectors | File | Notes |
|---|---|---|---|
| 23 | 105499 | ALLMOV.STR | FMV (320×240, 15 fps, XA audio); **verified** referenced at EXE `0x800B7C68` |
| 105522 | 1 | SYSTEM.CNF | boots `SLPS_019.16`, stack `0x801FFF00` |
| 105523 | 14200 | AIRS.XA | XA audio; **verified** LBA table at EXE `0x80011988..0x800119C0` |
| 119723 | 141 | DATA00.BIN | repeated `"TheAirs"` text filler (**guess**: padding) |
| 119864 | 16784 | BATTLE.XA | XA audio; **verified** LBA table at EXE `0x80011978..0x80011980` |
| 136648 | 141 | DATA01.BIN | byte-identical to DATA00 (**verified**, sha1) |
| 136789 | 20403 | S1.STR | FMV (320×240, 15 fps, XA audio); **verified** at EXE `0x800B7C48` |
| 157192 | 4684 | S3.STR | FMV (320×240, 15 fps, XA audio); **verified** at EXE `0x800B7C4C` |
| 161876 | 4368 | S4.STR | FMV (320×240, 15 fps, XA audio); **verified** at EXE `0x800B7C50` |
| 166244 | 30474 | S6_1.STR | FMV (320×240, 15 fps, XA audio); **verified** at EXE `0x800B7C54` |
| 196718 | 22785 | S6_2.STR | FMV (320×240, 15 fps, XA audio); **verified** at EXE `0x800B7C58` |
| 219503 | 29703 | ROLE.STR | staff roll FMV (320×240, 15 fps, XA audio; sampled frame shows English `"CG-MOVIE SECTION"`); **verified** at EXE `0x800B7C5C` |
| 249206 | 15697 | LOOP.STR | attract-mode opening FMV (320×240, 15 fps, XA audio; sampled frame shows English `"development NEXECE"`); **verified** at EXE `0x800B7C60..0x800B7C64` |
| 264903 | 141 | DATA02.BIN | byte-identical to DATA00 (**verified**, sha1) |
| 265044 | 13213 | CDIMG.BIN | 27,060,224 bytes, Mode 2 Form 1: main game data archive (**verified**) |
| 278257 | 416 | SLPS_019.16 | PS-X EXE (851,968 bytes), loads at `0x80010000`..`0x800DF800`, entry `0x8008EF74` (**verified**) |
| 278673 | 30474 | S777.STR | byte-identical to S6_1.STR (**verified**, sha1) |
| 309147 | 150 | (none) | empty sectors: submode 0, payload all zero (**verified**) |

## Disc access and in-place rebuild

- The EXE does **not** use `CdSearchFile` or ISO filenames for `CDIMG.BIN`, `*.STR`, or `*.XA`: every file is read by
  **hardcoded absolute disc LBA** (`CdIntToPos` at `0x800905D4`, `CdRead` at `0x80092468`). **verified** by
  disassembling `0x8003388C..0x80034038` and finding all LBA tables in `SLPS_019.16`.
- `dumpsxiso` 2.30 segfaults (exit 139) after extracting `S777.STR` and leaves `layout.xml` empty.
- **Verified rebuild** in `tools/disc.py` and `tests/test_disc.py`. After `check_rom.check()`, call
  `files = disc.unpack(ROM)`. Edit the bytearrays `files[disc.CDIMG]` and `files[disc.EXE]` at **file** offsets,
  keeping their lengths fixed. `disc.repack(ROM, OUT, files)` copies the track and rewrites all 13,629 sectors
  of those two files. The other LBAs, including XA and movies, stay untouched.
- Each 2,352-byte sector keeps its 24-byte header. EDC covers both copies of the XA subheader and the 2,048
  user bytes. For ECC, zero the four address/mode bytes in the calculation only. Compute P first and include
  it when computing Q. The test swaps two real EXE payloads with matching subheaders and checks every output
  byte against their known parity and the original sector addresses.
- `python -X utf8 tools/check.py` rebuilds in a temporary directory and compares every byte against the SHA-1
  checked original. This remains an identity test when the normal build starts applying edits.

## `CDIMG.BIN` file table (EXE `0x800B5F6C`, file `0x0A676C`)

**verified** by disassembling `0x8003388C` (loader), `0x80033AC0` (post-read dispatcher), `0x80033F9C`, and `0x80033FD8`,
and unpacking/decompressing entries from `CDIMG.BIN`.

- **Scene load index table:** EXE `0x800119F0` (file `0x0021F0`, `0x398` bytes = 115 groups × 4 `uint16` indices).
  `0x8003388C(group_id)` copies up to 4 entries from `0x800B5F6C[(idx + 1) * 64]` into the queue at `0x80174000`
  (`0xFFFF` maps to sentinel entry `0`).
- **Master table:** EXE `0x800B5F6C` (file `0x0A676C`), **108 entries × 64 bytes (`0x40`)** (`0x800B5F6C..0x800B7A6C`).
  Entry 0 is `0xFFFFFFFF` sentinel; entries `1..107` describe CDIMG chunks:
  - `word[0]`: `(nsec << 20) | abs_lba` (low 20 bits = absolute disc LBA; top 12 bits = sector count). Subtract
    `265044` (`0x40B54`) for the sector offset within `CDIMG.BIN`.
  - `word[1]`: RAM destination address (usually `0x80178000` staging buffer, or `0x800F8000` / `0x800F4000`).
  - `words[2..15]`: up to 7 post-read sub-command pairs `(s2, s1)` processed by `0x80033B80..0x80033ED4`
    (`0xFFFFFFFF` = unused). Let `op = s2 >> 28`, `sec_off = (s2 >> 16) & 0xFFF` (byte offset `sec_off * 2048` into
    staging buffer `0x80178000`):
    - `op 0`: LZSS decompress (`0x80015E40`) to `0x80160000`, then `LoadImage` to VRAM rect:
      `x = ((s2 & 0xF) << 6) + ((s1 >> 8) & 0xFF)`, `y = (((s2 >> 4) & 1) << 8) + (s1 & 0xFF)`,
      `w = (s1 >> 24) & 0xFF`, `h = ((s1 >> 16) & 0xFF) + 1`.
    - `op 1`: raw byte copy (`0x80033F68`) of `(s2 & 0xFFFF) * 2048` bytes from staging buffer to `s1` (or `0x800DF38C`
      if `s1 == 0`).
    - `op 2`: LZSS decompress (`0x80015E40`) to `s1` (e.g. `0x800F4000` for town event/collision tables).
    - `op 3`: raw `LoadImage` to VRAM directly from staging buffer.
    - `op 5, 6, 7, 8`: VAB/SEQ soundbank transfers (`0x8008E8C0` / `0x8008E940` / `0x8008EE30`).
    - `op 9`: backward byte copy (`0x80034040`).

### Dynamic entries (modified in RAM before loading)

- **Slot 50 (`0x800B6BEC`, `0x80033F9C(id)`):** sets `word[0] = 0x00740B54 + id * 7` (`CDIMG` sectors `0..224`,
  **32 × 7 sectors** = 14,336 B each, loaded to `0x800F8000`). Holds **character dialogue portraits** (128×104 8bpp +
  CLUT). **verified**.
- **Slot 52 (`0x800B6C6C`, `0x80033FD8(id)`):** sets `word[0] = 0x01C40C34 + id * 28` (`CDIMG` sectors `224..2016`,
  **64 × 28 sectors** = 57,344 B each, loaded to `0x800F8000`). Holds **location backgrounds** (256×216 8bpp + 512 B
  CLUT at `+0xD800`, packing a 320×160 view) and **6 world-map explanation screens** (`id 47..52`). **verified**.

### High-level `CDIMG.BIN` sector map (13,213 sectors total)

| Sectors | Count | Entries | Contents |
|---|---|---|---|
| `0..223` | 224 | dyn slot 50 (32×7s) | Character dialogue portraits (8bpp) **verified** |
| `224..2015` | 1792 | dyn slot 52 (64×28s) | Room/location backgrounds + 6 world-map slides (`47..52`) **verified** |
| `2016..2081` | 66 | entry 51 | Global SFX VAB body (`SsVabTransBody`) **verified** |
| `2082..2161` | 80 | entry 97 | Title/logos/Option/Museum screens (`+0`, 7 LZSS subs) + Museum/info scripts (`+70`, 161 LZSS subs) **verified** |
| `2162..2252` | 91 | entry 1 | Resident boot bundle: `0x801D3800` data (`+0..+56`), global UI/font VRAM pages (`+57/+69/+72/+74..+82`), News/Info Broker text (`+83`, sec `2245`) **verified** |
| `2253..8621` | 6369 | entries `2..33`, `81..96` | 16 town/island bundles: even entries = VRAM textures & location banners (`op0`); `81..96` = VAB audio (`op5`); odd entries (`3,5..33`) = 3D/map data + **16 dialogue script containers** (`hdr=0x800`) **verified**. Includes 138-sector gap `8150..8287` (unused town texture/VAB copy, **guess**). |
| `8622..11309` | 2688 | entries `34..47`, `98..106` | 7 sky/race/battle area bundles: even entries = sky VRAM textures/HUD (`op0`); odd entries (`35,37..47`) = sky data + **7 dialogue script containers** at `+81s` (`hdr=0x800`). Includes 156-sector gaps between blocks (**guess**: unused/padding). **verified** |
| `11310..11566` | 257 | entries `48, 49, 77..80, 107` | Battle/effect sprites (`49`), VAB (`79/107`), 3D/model pack (`48/78/80`) **verified** |
| `11567..12851` | 1285 | (uncovered by static table) | 5 more 257-sector stride blocks (`11692, 11949, 12206, 12463, 12720`) with identical `0x80` header offsets to `11435` (**guess**: additional sky/battle model packs or unused copies; no text found) |
| `12852..13212` | 361 | entries `53..76` | 24 enemy/Tapler/model packs (`hdr=0x80`, loaded to `0x800F4000`, unpacked via `0x8001D058`) **verified** |
