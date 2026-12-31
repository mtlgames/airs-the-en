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
| `0x800DF218..0x800EBFFF` | ~51 KB | Global state / BSS variables + task scheduler table (`0x800EB530`, stride `0x18`, 24-byte slots) |
| `0x800EF708..0x80157FFF` | ~418 KB | `malloc3` heap (`InitHeap3` at `0x800EF708+4`, `pc=0x8009B5BC`) + runtime asset/model buffers (`0x800F4000` `op2` town tables / `entries 53..76`; `0x800F8000` `entry 50`/`52` backgrounds) |
| `0x80158000..0x8015FFFF` | 32 KB | SEQ music / audio staging (`0x800331B0`, `0x80033340`) |
| `0x80160000..0x80167FFF` | 32 KB | LZSS decompression scratch buffer (VRAM uploads, graphics) |
| `0x80168000..0x8016FFFF` | 32 KB | LZSS decompressed LE-SJIS text buffer (Save msgs `0x800AAC24`, Item/Part descs `0x800AB32C`, News Market `0x801CD000` -> `0x80168000..0x8016E414`) |
| `0x80170400..0x801717FF` | 5 KB | Glyph scratch buffer (`0x80170400` / `0x80160400`) & scratchpad `0x1F800300` |
| `0x80171800..0x80173FFF` | 10 KB | **Active decompressed dialogue script buffer** (max original script: 9,250 B; limit 10,240 B before `0x80174000`!) |
| `0x80174000..0x80177FFF` | 16 KB | CD load queue (copied from `0x800B5F6C` by `0x8003388C`) |
| `0x80178000..0x801CBFFF` | ~336 KB | CD staging buffer (loaded town/sky/entry97 chunks; e.g. sky scripts at `0x801A0800`, entry97 scripts at `0x8019B000`) |
| `0x801CD000..0x801D0FFF` | 16 KB | Resident compressed News/Info Broker text (`entry[1]+83`, 16 KB copied at boot by `0x80015A64`) |
| `0x801D1000..0x801D37FF` | 10 KB | **Phase 7 narrow-strip engine (`engine_ram.bin` `0x801D1000..0x801D36FF` + 16-slot VRAM cache `0x801D3700..0x801D37FF`)**, verified zero across 8 live states and 0 static xrefs; unpacked at boot from `entry[1]+0x20E00` (`0x80198E00`) |
| `0x801D3800..0x801EFFFF` | 114 KB | Resident boot data (`entry[1] +0..+56`, loaded at boot via `op1`) |
| `0x801F0000..0x801FFFF0` | 64 KB | Stack top (`0x801FFFF0`) |

## Key RAM variables (verified in Phase 2 debug tool)

- **Task scheduler table (`0x800EB530`, stride `0x18` = 24 bytes per slot, 256+ slots):** **verified** (disassembly + live `warp.lua` / `strview.lua`).
  - Slot `0x0A` (`0x800EB620`): main mode task — Title task `0x800353C0` (state `u16 0x800EB62E`, cursor `u8 0x800EB632`) transitions into Town task `0x800201D4` (low byte `0xD4`).
  - Slot `0x80` (`0x800EC130`): Main Menu task `0x80023F2C` (cursor `0x800EC13E`, tab `0x800EC140` 1..4, subpage `0x800EC144` 0..3).
  - Slot `0x100` (`0x800ECD30`): Name Entry task `0x800440D4`.
- `0x800DF390` (`-0xC70(0x800E)`): current scene mode (`0xFF` = sky/race/battle, `0x80` = entry97/museum, else town). **verified**
- `0x800DF398` (`u8`): sky/battle substate (`0` = flight, `3` = trigger normal battle with enemy `0x800DF560`, `2` = active battle, `0x14` = boss battle). **verified** (`warp.lua`)
- `0x800DF3A4` (`u8`): ending/credits FMV flag (`0xFF` during `S6_1.STR`/`S6_2.STR`/`ROLE.STR`). **verified** (`warp.lua`)
- `0x800DF464` (`u32`): player Air (money, clamped `0..999999`). **verified** (`0x8001AD34`, `save.py`)
- `0x800DF500` (`u32`): current dialogue script read pointer (`0` when no script running). **verified**
- `0x800DF518` (`u16`): screen fade counter (`0` when fade is complete; title idle completes around frame `2013`). **verified** (`warp.lua`)
- `0x800DF588` / `0x800DF534` (`u16`): current town ID / region ID (`0..15`, indexes `0x800103A4`). **verified** (`warp.lua`, `save.py`)
- `0x800DF62C` (`u16`): sky/story progress variable (mapped with event flag `0x1BC` by `0x8002CA6C` to Sky zones `0..6`). **verified** (`warp.lua`)
- `0x800E00C1` (`u8`): town sub-state (`0` = Dock interactive, `0x0F` = Dock intro/transition, `0xFF` = 3D Island Map; setting `0xFF` + `0x800EB62E = 0x50` from Title warps cleanly to `0x800DF588`). **verified** (`warp.lua`)
- `0x800E00DF` (`u8`): shop/garage mode (`0x00` = Buy, `0xFF` = Sell, `0x80` = Tune). **verified** (`warp.lua`)
- `0x800E06F8`: player / companion / Tapler name character buffer (`u16` LE-SJIS, indexed by `★` script code). **verified** (`0x8001A7FC`, `save.py`)
- `0x800E1B10`: player inventory quantities (`u8[256]`, paired 1:1 with `0x800E1D20`; `0x80023490` hides items with qty `0`). **verified** (`warp.lua`, `save.py`)
- `0x800E1D20`: player inventory item IDs (`u16[256]`, `0xFFFF` = empty). **verified** (`0x8001AC28`, `save.py`)
- `0x800E2318`: event bitflags (`512` bytes = 4,096 bits, save payload `+0x578`; e.g., `0x144` / `0x2C4` Welcand states, `699` ending trigger). **verified** (`warp.lua`, `save.py`)
- `0x800E25A9` / `0x800E25AA` / `0x800E25AB` / `0x800E25AC`: dialogue cursor X (`0..15`), cursor Y, glyph color (`#N` -> `N*2+1`), text speed (`0` = instant). **verified** (`0x8001A744`, `strview.lua`)
- `0x800E25AE` / `0x800E25AF`: dialogue active flag / wait state (`0xFF` = `＠`, `0x80` = `☆`, `0x40` = `γ` choice). **verified** (`warp.lua`, `strview.lua`)
- `0x80170C00`: Town Dock action menu list (`u16` at `0x80170C02` is the action arg executed by `0x8002A390(arg)` on `circle`: `2`=Bounty, `4`=3D Town Map, `7`=Alarm Clock, `8`=Ranking, `9`=Buy, `10`=Sell, `11`=Tune, `12`=Save, `>=16`=run dialogue script ID). **verified** (`warp.lua`, `strview.lua`)
- **Built-in debug/warp scripts:** Resident EXE script `99` (`0x800A864C[99]`) is a town/shortcut menu (`浮空 / ショートカット`), and script `2` is a character/background test menu (`エンフラいろいろチェック`).

## Free space (`watch.lua` + static xref verified)

Verified in Phase 2 using a multi-range `watch.lua` memory-access trace (`work/qa/p2_test_watch/log.txt`, run across Boot -> Title -> Town 0 -> Main Menu -> Sky 0 -> Battle with `--debugger`) plus a full static `lui`/pointer scan of `SLPS_019.16`:

- **WARNING:** `0x800DF218..0x800DF800` (1,512 zero bytes at the end of `SLPS_019.16`) is **LIVE BSS** (holds
  `0x800DF500`, `0x800DF390`, `0x800DF464`, etc.). **NEVER** put code or static data there!
- **Verified FREE permanent EXE code/data caves (2,624 bytes total — safe for Phase 5 VWF/font/hook code):**
  - `RAM 0x800A3588..0x800A3758` (`file 0x093D88..0x093F58`, **464 bytes**) — **verified FREE** (`0` static xrefs, `0` game reads/writes; only BIOS EXE-load writes at `pc=0xBFC0D864`).
  - `RAM 0x800BB054..0x800BB8C4` (`file 0x0AB854..0x0AC0C4`, **2,160 bytes**) — **verified FREE** (`0` static xrefs, `0` game reads/writes; only BIOS EXE-load writes at `pc=0xBFC0D864`).
- **Rejected candidates (NOT FREE — do NOT use):**
  - `RAM 0x800C65D8..0x800C69FC` (1,060 B) — **NOT FREE** (`49` static `lui`/pointer xrefs in EXE/PsyQ).
  - `RAM 0x800C701D..0x800C8088` (4,203 B) — **NOT FREE** (`12` static `lui`/pointer xrefs in EXE/PsyQ).
  - `RAM 0x80110000..0x80157FFF` (~288 KB) — **NOT FREE** (active `malloc3` heap initialized via `InitHeap3(0x800EF708+4)` at `pc=0x8009B5BC`; `watch.lua` logged 134,841 reads / 347,229 writes).
- **Disc / `CDIMG.BIN` space:**
  - Each of the 24 script containers currently has ~1.4–5.4 KB of unused slack within its existing sector count.
  - Larger repacked blocks can also use `CDIMG.BIN` gaps (e.g. `1285` sectors at `11567..12851`, or the `150` empty
    sectors at disc tail `309147..309296`) if verified unused, by updating the corresponding `word[0]` in `0x800B5F6C`
    (and `0x800103A4` if a script sub-container shifts within a town chunk).
