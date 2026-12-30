# EXE header, RAM map, and free space

## PS-X EXE header (`SLPS_019.16`)

**verified** from `work/disc/tree/SLPS_019.16` (LBA `278257`, 416 sectors = 851,968 bytes = `0xD0000`).

- Magic: `PS-X EXE`
- Load address (`t_addr`): `0x80010000`
- Text+data size (`t_size`): `0x000CF800` (end = `0x800DF800`, file offset `0x800` -> RAM `0x80010000`, so
  `ram = 0x8000F800 + file_off` — use `.open "SLPS_019.16", 0x8000F800` in `armips`)
- Entry point (`pc0`): `0x8008EF74`
- Initial stack (`sp_addr`): `0x801FFFF0` (`SYSTEM.CNF` sets `0x801FFF00`)
- No overlays: all game code resides in `SLPS_019.16` (`0x80015700..0x800A0000` approx; `0x80010000..0x800156FF` is
  rodata/PsyQ strings, `0x800A0000..0x800DF7FF` is initialized data + BSS).

## Main RAM map

**verified** from `SLPS_019.16` disassembly and `CDIMG.BIN` load table `0x800B5F6C`:

| RAM range | Size | Purpose |
|---|---|---|
| `0x80010000..0x800DF7FF` | ~830 KB | `SLPS_019.16` (rodata, game code, PsyQ libs, static data, resident scripts, tables) |
| `0x800DF218..0x800E6FFF` | ~32 KB | Global state / BSS variables (NOTE: `0x800DF500` = dialogue ptr, `0x800DF390` = scene mode, `0x800E06F8` = player/Tapler names, `0x800EB53C` = 24-byte sprite table) |
| `0x800F4000..0x800F7FFF` | 16 KB | `op2` decompressed town tables / `entries 53..76` model packs |
| `0x800F8000..0x80105FFF` | 56 KB | `entry 50` portraits / `entry 52` 8bpp backgrounds (`+0xD800` CLUT) |
| `0x80158000..0x8015FFFF` | 32 KB | SEQ music / audio staging (`0x800331B0`, `0x80033340`) |
| `0x80160000..0x80167FFF` | 32 KB | LZSS decompression scratch buffer (VRAM uploads, graphics) |
| `0x80168000..0x8016FFFF` | 32 KB | LZSS decompressed LE-SJIS text buffer (Save msgs `0x800AAC24`, Item/Part descs `0x800AB32C`, News Market `0x801CD000` -> `0x80168000..0x8016E414`) |
| `0x80170400..0x801717FF` | 5 KB | Glyph scratch buffer (`0x80170400` / `0x80160400`) & scratchpad `0x1F800300` |
| `0x80171800..0x80173FFF` | 10 KB | **Active decompressed dialogue script buffer** (max original script: 9,250 B; limit 10,240 B before `0x80174000`!) |
| `0x80174000..0x80177FFF` | 16 KB | CD load queue (copied from `0x800B5F6C` by `0x8003388C`) |
| `0x80178000..0x801CBFFF` | ~336 KB | CD staging buffer (loaded town/sky/entry97 chunks; e.g. sky scripts at `0x801A0800`, entry97 scripts at `0x8019B000`) |
| `0x801CD000..0x801D37FF` | 26 KB | Resident compressed News/Info Broker text (`entry[1]+83`, 15,170 B compressed, copied at boot by `0x80015A74`) |
| `0x801D3800..0x801EFFFF` | 114 KB | Resident boot data (`entry[1] +0..+56`, loaded at boot via `op1`) |
| `0x801F0000..0x801FFFF0` | 64 KB | Stack top (`0x801FFFF0`) |

## Key RAM variables (for Phase 2 debug tool)

- `0x800DF500` (`-0xB00(0x800E)`): current dialogue script read pointer (`0` when no script running). **verified**
- `0x800DF390` (`-0xC70(0x800E)`): current scene mode (`0xFF` = sky/race/battle, `0x80` = entry97/museum, else town). **verified**
- `0x800DF588` (`-0xA78(0x800E)`): current town ID (`0..15`, indexes `0x800103A4`). **verified**
- `0x800DF464` (`-0xB9C(0x800E)`): player Air (money, clamped `0..999999`). **verified** (`0x8001AD34`)
- `0x800E06F8`: player / companion / Tapler name character buffer (u16 LE-SJIS, indexed by `★` script code). **verified** (`0x8001A7FC`)
- `0x800E25A9` / `0x800E25AA`: dialogue box cursor X (column `0..15`) and Y (row). **verified** (`0x8001AE04`, `0x8001BB44`)
- `0x800E25AB`: dialogue glyph color index (`#N` sets `N*2 + 1`). **verified** (`0x8001A744`)
- `0x800E25AE`: dialogue active flag. **verified** (`0x8001A504`)
- `0x800E1D20`: player inventory array (`u16[400]`). **verified** (`0x8001AC28`)
- **Built-in debug/warp scripts!** Resident EXE script `99` (`0x800A864C[99]`) is a full town/shortcut warp menu (`浮空 / ショートカット -> ウエルカンド / ハイソヒルズ / シャンチェン / 次...`), and script `2` is a character/background test menu. Triggering `0x8001BBC4(id)` or `0x8003388C(group)` will power the Phase 2 debug tool!

## Free-space candidates (MUST verify with `watch.lua` before using!)

- **WARNING:** `0x800DF218..0x800DF800` (1,512 zero bytes at the end of `SLPS_019.16`) is **LIVE BSS** (holds
  `0x800DF500`, `0x800DF390`, `0x800DF464`, etc.). **NEVER** put code or static data there!
- **EXE zero-run candidates (guess — verify zero writes/reads before using):**
  - `file 0x0AB854..0x0AC0C4` (`RAM 0x800BB054..0x800BB8C4`, 2,160 bytes)
  - `file 0x0B6DD8..0x0B71FC` (`RAM 0x800C65D8..0x800C69FC`, 1,060 bytes)
  - `file 0x0B781D..0x0B8888` (`RAM 0x800C701D..0x800C8088`, 4,203 bytes)
  - `file 0x093D88..0x093F58` (`RAM 0x800A3588..0x800A3758`, 464 bytes)
- **RAM candidates (guess — check malloc/heap and `watch.lua`):**
  - `0x80110000..0x80157FFF` (~288 KB): only 1 `lui 0x8011` ref in the entire EXE; likely unused or 3D packet/OT space
    (verify with `watch.lua` across town + sky + battle!).
  - Extending `SLPS_019.16` is NOT straightforward without checking `0x800DF800` BSS right after it; instead, code hooks
    can live in verified EXE zero-runs or be loaded from `CDIMG.BIN` `entry[1]` into verified free RAM at boot.
- **Disc / `CDIMG.BIN` space:**
  - Each of the 24 script containers currently has ~1.4–5.4 KB of unused slack within its existing sector count.
  - Larger repacked blocks can also use `CDIMG.BIN` gaps (e.g. `1285` sectors at `11567..12851`, or the `150` empty
    sectors at disc tail `309147..309296`) if verified unused, by updating the corresponding `word[0]` in `0x800B5F6C`
    (and `0x800103A4` if a script sub-container shifts within a town chunk).
