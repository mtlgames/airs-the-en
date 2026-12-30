# Text encodings, tables, and script control codes

*The Airs* stores Japanese text in **three distinct encodings** across `SLPS_019.16` and `CDIMG.BIN`. All ranges,
tables, and control codes below are **verified** from disassembly and full-corpus decompression/walking.

---

## 1. Big-Endian Shift-JIS Dialogue Scripts (LZSS-compressed)

**Total corpus:** **2,532 scripts** (**2,278,672 bytes** decompressed; **570,789** visible SJIS characters + **243,836**
control ops; max single script = **9,250 B**, RAM buffer limit = `0x80171800..0x80173FFF` = **10,240 B**).
**verified** by decompressing and walking all 2,532 scripts with 0 errors and 0 unknown codes (`work/verify_all_ctrl_codes.py`).

### Script locations

1. **Resident EXE scripts (IDs `0..99`, 100 scripts, 4,830 B decompressed):**
   - Offset table: EXE `0x800A864C` (file `0x098E4C`), `uint32[100]` relative to `0x800A7B14` (file `0x098314`).
   - Includes **built-in debug/warp scripts**: `res[2]` (`エンフラいろいろチェック`, character/BG test) and `res[99]`
     (`ショートカット`, town warp shortcut menu!). Also `res[1]` (bounty info), `res[44]` (demo/save stub), `res[45]`,
     and `res[80..93]` (`／0132..0145` redirects).
2. **`CDIMG.BIN` script containers (IDs `100+`, 24 containers, 2,432 scripts, 2,273,842 B decompressed):**
   - Loaded by `0x8001BBC4..0x8001BDBC`: for `id >= 100`, reads `uint32` offset `offs[id - 100]` from the container's
     `0x800`-byte header and LZSS-decompresses to `0x80171800`.
   - **16 Town containers** (`CDIMG` odd entries `3, 5, ..., 33`): container offset within each chunk is given by the
     16-word EXE table at `0x800103A4` (file `0x000BA4`, indexed by town ID `0x800DF588`).
   - **7 Sky / Race / Battle containers** (`CDIMG` entries `35, 37, 39, 41, 43, 45, 47`, scene mode `0x800DF390 == 0xFF`):
     always at `+81` sectors (`0x801A0800` in staging buffer).
   - **1 Museum / Info container** (`CDIMG` entry `97`, scene mode `0x800DF390 == 0x80`): always at `+70` sectors
     (`0x8019B000` in staging buffer).

| Entry | CDIMG sec | Rel sec | Avail B | Used B | Scripts | Decomp B | Role |
|---|---:|---:|---:|---:|---:|---:|---|
| 3 | 2683 | +127 | 88,064 | 83,466 | 163 | 151,758 | Town 0 (Welcand) |
| 5 | 3099 | +101 | 77,824 | 72,131 | 160 | 121,080 | Town 1 |
| 7 | 3503 | +71 | 26,624 | 22,457 | 36 | 37,280 | Town 2 |
| 9 | 3895 | +99 | 63,488 | 59,019 | 103 | 101,034 | Town 3 |
| 11 | 4318 | +110 | 28,672 | 22,588 | 25 | 43,192 | Town 4 |
| 13 | 4712 | +103 | 100,352 | 95,013 | 101 | 204,610 | Town 5 |
| 15 | 5142 | +83 | 86,016 | 81,747 | 82 | 174,386 | Town 6 |
| 17 | 5578 | +120 | 86,016 | 81,461 | 168 | 137,214 | Town 7 |
| 19 | 5996 | +100 | 34,816 | 29,964 | 52 | 49,280 | Town 8 |
| 21 | 6346 | +72 | 22,528 | 17,140 | 27 | 31,334 | Town 9 |
| 23 | 6757 | +116 | 75,776 | 71,214 | 108 | 139,886 | Town 10 |
| 25 | 6957 | +49 | 14,336 | 8,918 | 11 | 13,380 | Town 11 |
| 27 | 7342 | +101 | 28,672 | 24,136 | 49 | 38,256 | Town 12 |
| 29 | 7713 | +78 | 30,720 | 26,160 | 33 | 49,902 | Town 13 |
| 31 | 8121 | +127 | 59,392 | 54,527 | 96 | 95,694 | Town 14 |
| 33 | 8580 | +127 | 86,016 | 81,422 | 164 | 144,400 | Town 15 |
| 35 | 8976 | +81 | 36,864 | 33,326 | 91 | 50,660 | Sky / Race 0 |
| 37 | 9348 | +81 | 61,440 | 57,957 | 112 | 100,820 | Sky / Race 1 |
| 39 | 9732 | +81 | 65,536 | 62,477 | 130 | 108,820 | Sky / Race 2 |
| 41 | 10118 | +81 | 90,112 | 86,087 | 161 | 152,044 | Sky / Race 3 |
| 43 | 10516 | +81 | 57,344 | 54,275 | 126 | 97,120 | Sky / Race 4 |
| 45 | 10898 | +81 | 79,872 | 77,528 | 164 | 158,152 | Sky / Race 5 |
| 47 | 11291 | +81 | 38,912 | 35,457 | 109 | 56,896 | Sky / Race 6 |
| 97 | 2152 | +70 | 20,480 | 19,093 | 161 | 16,644 | Museum / Tapler specs |

### Dialogue script control codes (`0x8001A520..0x8001AD80`)

All arguments are encoded as **fullwidth Shift-JIS digits/characters** (`０`..`９` = `0x824F..0x8258`, where each
parser subtracts `0x4F` from the second byte). **There are NO byte offsets inside scripts**: `βNN` linearly scans
from `0x80171800` for `αNN` (`0x80016748`), so dialogue strings can grow or shrink freely (within the 10,240 B script
buffer)!

| Code | Glyph | Total bytes | Parser | Effect (**verified** from disassembly) |
|---|---|---:|---|---|
| `0x814F` | `＾` | 10 | `0x8001CEE4` (4 digits) | Set portrait / speaker sprite (`0x8001B150`) |
| `0x8159` | `〆` | 10 | `0x8001CEE4` (4 digits) | Event / scene / camera action (`0x80017758`) |
| `0x815E` | `／` | 10 | `0x8001CEE4` (4 digits) | Chain / jump to another script ID (`0x8001BBC4`) |
| `0x8162` | `｜` | 6 | `0x8001B114` (2 digits) | Engine command `00..99` (`0x8001BDF4` jump table `0x80010440`, e.g. `｜05` end, `｜09` branch on condition) |
| `0x818F` | `￥` | 2 | none | **Newline** (`col = 0`, `row++`, reset color to `0xF`) |
| `0x8191` | `￠` | 4 | `0x8001B0F0` (1 digit) | Screen / portrait helper (`0x80016C1C`) |
| `0x8194` | `＃` | 4 | `0x8001B0F0` (1 digit) | Set text color (`0x800E25AB = digit * 2 + 1`; `#6` also sets speed=1) |
| `0x8197` | `＠` | 2 | none | **Page wait + clear box** (`0x8001A834`) |
| `0x8199` | `☆` | 2 | none | Button wait without clearing (`0x8001A870`) |
| `0x819A` | `★` | 4 | `0x8001B0F0` (1 char) | **Insert character from player/Tapler name buffer** `0x800E06F8[(arg - 0x11) * 2]` (`★０..★５`, `★Ｇ..★Ｌ`) |
| `0x819B` | `○` | 6 | `0x8001B114` (2 digits) | Set text typing delay (`0x800E25AC`) |
| `0x819C` | `●` | 4 | `0x8001B0F0` (1 digit) | Set `0x800DF3C8` |
| `0x819E` | `◎` | 6 | `0x8001B114` (2 digits) | Sub-command (`0x8001CC04`) |
| `0x819F` | `◆` | 10 | `0x8001CEE4` (4 digits) | Play SFX/BGM (`0x80032D84`) |
| `0x81A0` | `□` | 10 | `0x8001CF90` (sign+3d) | Give (`< 1000`, `0x8002F3C8`) or remove (`>= 1000`, `0x8002F61C`) item/part |
| `0x81A6` | `※` | 10 | `0x8001CEE4` (4 digits) | Trigger shop / facility / battle (`0x80036960`) |
| `0x81A7` | `〒` | 4 | `0x8001B0F0` (1 digit) | Set speaker voice/blip/pos (`0x800E25B3`) |
| `0x83BF` | `α` | 6 | `0x8001B114` (2 digits) | **Label definition `αNN`** (no-op when executed) |
| `0x83C0` | `β` | 6 | `0x8001B114` (2 digits) | **Goto label `αNN`** (`0x80016748`) |
| `0x83C1` | `γ` | 4 | `0x8001B0F0` (1 digit) | **Show N-way choice prompt** (`0x8001A9B8`, followed by `N` `βNN` targets) |
| `0x83C2` | `δ` | 2 | none | Load condition counter from `0x800DF58C` (clamped to 5) |
| `0x83C3` | `ε` | 2 | none | **End script** (sets `0x800DF500 = 0`) |
| `0x83C6` | `θ` | 2 | none | Load condition counter from `0x800DF614` (clamped to 5) |
| `0x83CA` | `μ` | 2 | none | Advance in-game clock (`0x800DF4DC += 0x708`) |
| `0x83CE` | `π` | 2 | none | Begin choice text block (`0x800E25AE = 0x80`) |
| `0x8754` | `Ⅰ` | 2 | none | Reset condition counter to 0 (also renders blank in `0x8001AE74`) |
| `0x8755` | `Ⅱ` | 10 | `0x8001CEE4` (4 digits) | Check event flag (`0x800167BC`), increment cond counter if set |
| `0x8756` | `Ⅲ` | 20 | `0x8001B964` (2× `CEE4`) | Check time-of-day range (`ⅢHHMMⅢHHMM`), increment cond counter if in range |
| `0x8757` | `Ⅳ` | 14 | `0x8001B038` (6 digits) | Check player Air (money) `>= N`, increment cond counter |
| `0x8758` | `Ⅴ` | 10 | `0x8001CEE4` (4 digits) | Set event flag ON (`0x800167BC(id, 1)`) |
| `0x8759` | `Ⅵ` | 10 | `0x8001CEE4` (4 digits) | Set event flag OFF (`0x800167BC(id, 2)`) |
| `0x875A` | `Ⅶ` | 10 | `0x8001CF90` (sign+3d) | Modify fame/popularity `0x800DF470` (clamped `0..99`) |
| `0x875B` | `Ⅷ` | 14 | `0x8001B038` (sign+5d) | Add/subtract Air (money) `0x800DF464` (clamped `0..999999`) |
| `0x875C` | `Ⅸ` | 10/20 | `0x8001B9E8` | Check day/weekday (0 occurrences across all 2,532 scripts) |
| `0x875D` | `Ⅹ` | 10 | `0x8001CF90` (4 chars) | Check inventory `0x800E1D20[400]` for item ID, increment cond counter |

---

## 2. Little-Endian Shift-JIS Fixed-Width Tables (and BE-SJIS Save Header)

Each character is stored as a little-endian `uint16` (`40 81` = `　`, padded with `0x8140` or `0x8754`), loaded via
`lhu` and rendered through `0x8001AE74`. **verified** from disassembly of all callers.

| Location | Compression | Decomp size | Format | Contents |
|---|---|---:|---|---|
| EXE `0x800ADD10..0x800AE6F0` (file `0x09E510..0x09EEF0`) | none | 2,528 B | 79 × 32 B (16 chars) | Town location/action descriptions (`浮空機の改造をします`, etc., caller `0x8002A028` -> `0x80042F40`) |
| EXE `0x800B8068..0x800B8380` (file `0x0A8868..0x0A8B80`) | none | 792 B | 11 × 72 B (36 chars) | Title Load screen messages (`メモリーカード・チェック中です`, `エアーズのデータ、ないみたい・・・`, etc.; **verified** live in `work/qa/recon_newgame/sheet.png`; callers `0x8003745C..0x80037A80` -> `0x800272B4`) |
| EXE `0x800B8CE0..0x800B8D20` (file `0x0A94E0..0x0A9520`) | none | 64 B | **BE-SJIS** | PS1 Memory Card save-file title (`エアーズ　？？？？？？　データ０００の月００日ａ...`) |
| EXE `0x800AAC24` (file `0x09B424`) | LZSS (649 B) | 2,376 B | 22 × 108 B (54 chars) | In-game Save/Memory Card messages (decompressed to `0x80168000` at `0x80022534`, callers `0x80026458..0x80027230` -> `0x800272B4`) |
| EXE `0x800AB32C` (file `0x09BB2C`) | LZSS (4,169 B) | 16,240 B | 232 × 70 B (35 chars) | **Item & Tapler Part descriptions** (decompressed to `0x80168000` at `0x80023E3C`, callers `0x800222E4..0x8002CC10` -> `0x80042F40`) |
| `CDIMG.BIN` entry[1]+83 (sec `2245`) | LZSS (15,170 B) | 25,620 B | 129 × 20 B (10 chars) + 128 × 180 B (90 chars) | **News / Info Broker titles** (`0x0000..0x0A14`, padded with `0x8754` `Ⅰ`) & **articles** (`0x0A14..0x6414`); copied to `0x801CD000` at boot, decompressed to `0x80168000` at `0x800223B0`/`0x80023E10` |

---

## 3. Custom 1-Byte Bitmap Font Tables (`0x800C17CC` -> `e1_s57`)

Single-byte indices `0x00..0xF7` mapped to Shift-JIS by `0x800C17CC` (file `0x0B1FCC`) and rendered via sprite IDs
`0xF000 + byte` (`0x8002FD90` and inline `ori 0xF000` loops). **verified** by tracing every caller of `0x8002FD90`
and every `ori rX, $zero, 0xF000` instruction in `SLPS_019.16`.

| EXE RAM (file offset) | Size / Stride | Contents |
|---|---|---|
| `0x800A5FD4..0x800A68E4` (`0x0967D4..0x0970E4`) | 232 × 10 B (00-padded) | **Item & Tapler Part names** (`パスポート` .. `タイニーシェル` .. weapons, matching `0x800AB32C` descriptions 1:1) |
| `0x800A68E4..0x800A6910` (`0x0970E4..0x097110`) | 10 B records | Tune/shop labels (`ＥＸＩＴ`, `ノーマルパーツ`, `Ｌｖ．２チューン`, `チューンＭＡＸです`) |
| `0x800A6910..0x800A6B04` (`0x097110..0x097304`) | 50 × 10 B (00-padded) | **God Skills / Commands (copy 1 — menu)** (`りだつ１`, `せっきんふくう１`, ..., `オールファイア！`, `？？？？？？`, `ナシ`) |
| `0x800A71FC..0x800A7214` (`0x0979FC..0x097A14`) | 4 × 6 B | **Default names:** `ティガロ` (Tigaro), `アイラン` (Airan), `ピッキィ` (Picky), `タプラーＪｒ` (Tapler Jr) |
| `0x800ADA9C..0x800ADAB0` (`0x09E29C..0x09E2B0`) | 3 × 6 B | **Preset Tapler model names:** `エッジＳＰ`, `リトルエッジ`, `ラヴクトＳＰ` |
| `0x800C19BC..0x800C1B24` (`0x0B21BC..0x0B2324`) | 3 pages | **Name entry keyboard layout & tab labels** (`ひらがなＲ１`, `←Ｌ１カタカナアルファベットＲ１`, `←Ｌ１ひらがな`; already includes `A-Z`, `a-z`, `0-9`) |
| `0x800C1B24..0x800C1CA4` (`0x0B2324..0x0B24A4`) | ~64 × 6 B | **Preset / random name generator list** (`チャーハン`, `アンディ`, ..., `ウエルカンド`, `ラヴクト`, ...) |
| `0x800C3358..0x800C33E0` (`0x0B3B58..0x0B3BE0`) | `0xFF`-terminated | **Battle HUD & victory/level-up messages** (`エア：`, `アイテム：`, `これ...アイテムをもてないので...をあきらめた`, `ＬＥＶＥＬ`, `ＵＰ！！`, `アップＧＰ：`, `ゴッドスキル：`) |
| `0x800C33E1..0x800C36DF` (`0x0B3BE1..0x0B3EDF`) | `0xFF`-terminated in records | **God Skills / Commands (copy 2 — battle)** (`りだつ１`, `せっきんふくう`, ..., `しゅうり`, `そうてんてつだい`, ..., `ナシ`) — **duplicate copy; must translate both!** |
| `0x800C36EE..0x800C37F0` (`0x0B3EEE..0x0B3FF0`) | 26 × 10 B (2 B header + 8 B name) | **Battle weapon / special attack names** (`スパークエナジー`, `サンダーエナジー`, ..., `ラストキャノン`) |

*(Note: verify in Phase 4/5 whether any additional short 1-byte strings exist near `0x800DEF58` (`リタイア`) or inside
`0x800A0000..0x800DF000` when the marker build runs.)*
