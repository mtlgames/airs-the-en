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

**Allocation warning.** Extent below counts from the header through the end of the CDIMG entry. Towns
also hold a separate opcode-2 stream there. Use the exclusive `limit` in each extracted file for insertion.
`tools/extract.py` derives it from the loader command and verifies that only zero bytes follow the last
script up to that boundary. All 100 resident streams run contiguously up to their pointer table.

| Entry | CDIMG sec | Rel sec | Extent B | Used B | Scripts | Decomp B | Role |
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
| `0x819E` | `◇` | 6 | `0x8001B114` (2 digits) | Sub-command (`0x8001CC04`) |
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
| `0x800A68E4..0x800A6910` (`0x0970E4..0x097110`) | 10 B, 2 pad, 3 × 10 B, 2 pad | EXIT (some draws read only 8 B) and three tune labels starting at `0x800A68F0` (caller `0x8002E5BC`) |
| `0x800A6910..0x800A6B04` (`0x097110..0x097304`) | 50 × 10 B (00-padded) | **God Skills / Commands (copy 1 — menu)** (`りだつ１`, `せっきんふくう１`, ..., `オールファイア！`, `？？？？？？`, `ナシ`) |
| `0x800A71FC..0x800A7214` (`0x0979FC..0x097A14`) | 4 × 6 B | **Default names:** `ティガロ` (Tigaro), `アイラン` (Airan), `ピッキィ` (Picky), `タプラーＪｒ` (Tapler Jr) |
| `0x800ADA9C..0x800ADAB0` (`0x09E29C..0x09E2B0`) | 3 × 6 B | **Preset Tapler model names:** `エッジＳＰ`, `リトルエッジ`, `ラヴクトＳＰ` |
| `0x80010744..0x8001078C` (`0xF44..0xF8C`) | 3 × 24 B | Save/load slot messages. 80022A44 copies 72 bytes to the stack. 80022F4C, 80022FB4 and 800230D4 read bad, empty and checking labels. |
| `0x800AF3C8..0x800AF6F0` (`0x09FBC8..0x09FEF0`) | 101 × 8 B | Character/test names including two blank slots. No direct EXE pointer or matching LUI pair found. The 343B8 load addresses 800DF3C8. TEST_NAMES redirects town 1's list to prove the 8-cell sprite format. Retail use remains unconfirmed. |
| `0x800AF6F4..0x800AF794` (`0x09FEF4..0x09FF94`) | 20 × 8 B | Inventory and equipment categories. Four bytes before the start are data. Callers at `0x8002C610`, `0x8002C66C`, `0x8002C6E8`, `0x8002C7BC` use `0x80030FCC`. |
| `0x800B0EA4..0x800B1694` (`0x0A16A4..0x0A1E94`) | 254 × 8 B | Town NPC names. `0x80030E48` copies 16 absolute pointers from `0x80011358` (file `0x1B58`). All point at アイラン, last two reuse the first list. |
| `0x800B1694..0x800B1734` (`0x0A1E94..0x0A1F34`) | 20 × 8 B | Race teams. Slot zero filled at runtime by `0x800316F0` and `0x80031898`, followed by 19 names. |
| `0x800C19BC..0x800C1B24` (`0x0B21BC..0x0B2324`) | 3 × 120 B | `0x800447CC` draws 117 cells per page. 100 keyboard cells, 7 left and 10 right tab cells, then 3 unused bytes. Preserve the extra sprite `[F8]` after R1. |
| `0x800C1B24..0x800C1CA4` (`0x0B2324..0x0B24A4`) | ~64 × 6 B | **Preset / random name generator list** (`チャーハン`, `アンディ`, ..., `ウエルカンド`, `ラヴクト`, ...) |
| `0x800C3358..0x800C33E0` (`0x0B3B58..0x0B3BE0`) | `0xFF`-terminated | **Battle HUD & victory/level-up messages** (`エア：`, `アイテム：`, `これ...アイテムをもてないので...をあきらめた`, `ＬＥＶＥＬ`, `ＵＰ！！`, `アップＧＰ：`, `ゴッドスキル：`) |
| `0x800C33E0..0x800C36E0` (`0x0B3BE0..0x0B3EE0`) | 48 × 16 B | Battle skills. Six data bytes then up to 10 glyphs, stopping at FF (`0x8007FC2C`). 42 populated fields. Translate separately from menu skills. |
| `0x800C36EC..0x800C37F0` (`0x0B3EEC..0x0B3FF0`) | 26 × 10 B | Two header bytes then eight attack-name cells starting at `0x800C36EE`. The preceding 12 bytes after the skills are indices. |
| `0x800DEF90..0x800DEF94` (`0x0CF790..0x0CF794`) | 4 B | リタイア, copied at `0x80031DAC`. |
| `0x800AAEB0` (`0x09B6B0`, LZSS 1,148 B -> 3,444 B) | 41 × 84 B (22 populated) | **Calendar event descriptions** (rows 0..4, 24..40; decompressed to `0x80160000` at `0x800224A4`, drawn at `0x80023AEC` as 3 × 28-char bitmap font, byte 0 = `'0'..'4'` icon type). Extracted to `script/calendar_events.json`, translated, reviewed, and repacked in `tools/insert.py` with `cal_char_hook` (`0x80023BB0` -> `, ' "` at `status.png` `0xF133..0xF135`). |
| `0x800ADCA8` (`0x09E4A8`, 8×6 B) & `0x800A9738..0x800A995F` (`0x099F38`, 5×8×6 B) | 6-byte sprite records | Main menu `バイブレーション` (`Vibration`) and race-results checkpoint town names (`South Island`, `Biara`, `Yapunya`, `Roppand`, `Welcand`), patched via narrow strips in `tools/insert.py`. |

The battle result text has two position bytes per record. Three 8-byte records at `0x800C3360` hold
reward labels. Three 10-byte records at `0x800C3398` form one inventory-full message (アイテ / ム).
Four 10-byte records at `0x800C33B8` hold level-up labels. The intervening data and FF terminators
must survive insertion. Verified the strides at `0x8007DE0C`, `0x8007DA60` and `0x8007D3BC`.

## Phase 4 source format and coverage

Run `python -X utf8 tools/extract.py --check` for just the corpus or `python -X utf8 tools/check.py`
for the full suite. The default dump refuses existing files. Only use `--force` to intentionally
discard all translations. `--lang` selects the translation field (default `en`).

- `script/*.json` contains 25 dialogue banks and 19 fixed blocks. All offsets and sizes are bytes.
  The file-level or script-level offset points into the named disc file. `packed` is the original
  stream size, `size` the uncompressed length, `ptr` the file offset of the pointer.
- Each dialogue `layout` interleaves control runs and entry IDs. Runs start with `[` or a fullwidth
  space. IDs combine bank, decimal script number and original hex byte offset within the decompressed
  stream. Read through the full stream including branches after end commands. `speaker` records the last
  portrait argument in storage order, a context hint only. Inline tokens use ASCII arguments where
  possible. Keep the paired Ⅲ inside time checks. Preserve the original operands for roundtrip.
  For insertion use `markers.name_operand`. 8001B110 and 8001A7E8 subtract 60 hex from the
  trailing byte, then index 24 words. The original ￥ in sky1_210_0014 would read index 47
  instead of L after G..K. The digits in res_001_016C underflow. Map those to A..F, the
  player addressed by the broker. Both corrections affect only the inserted stream.
- Fixed IDs use E or C, the block's hex file offset and the field's hex offset within the raw block.
  `max` is the original field length in bytes, excluding FF. `data` holds [offset, length] pairs for
  headers, padding, reserved slots and terminators. Preserve these directly from the original block.
  Rows with `status=data` include keyboard layouts, blanks and the first NPC in each town.
  80030EB4 replaces six bytes of those 14 unique rows with the current companion name. Keep
  the trailing two spaces. B9 and [F8] are the keyboard tab arrows. Do not count them as letters.
  Keep punctuation-only rows and `[pad]` (LE 8754) in the source.
- Card title cells are numbered 0..31. Use `markers.card_title` as a template. The game
  supplies name 5..10, slot 15..16, month 17..19, day 20..21, a/p 23, hour 25..26,
  minutes 28..29 and progress 30..31. Several writes replace just the low byte of an SJIS word.
  The marker hook replaces the code-built 水の月 etc. at 80038470 with space, 1..4 and slash.
  The save gate verifies the actual title on an emulator scratch card. The console file manager
  is external to the game. Its display was not tested.
- `tbl/jp.tbl` contains the SJIS words in use including the game's 8187 heart. `tbl/bitmap.tbl`
  derives from the 248-word EXE glyph table. The second space code B7 and out-of-table sprites
  use byte escapes. The check regenerates both maps, compares source fields and re-encodes every
  original text span. Of 59,128 fixed bytes, 58,390 are decoded and 738 explicitly retained as data.
- An unmasked search for name bytes, SJIS kana and sprite runs across the EXE, CDIMG and decompressed
  resources found the additional tables above. `python -X utf8 tools/bitmap_scan.py 0x9FBC8 0x9FEF0`
  inspects an EXE range. Without arguments it lists possible missed kana runs in the EXE data area.
  The scan is heuristic. Marker screens must still check short strings, code-built labels and graphics.
