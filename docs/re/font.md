# Fonts and text rendering

The game uses **two completely separate font engines** (**verified** from `SLPS_019.16` disassembly and unpacked VRAM
textures):

## 1. BIOS Kanji Font (`Krom2RawAdd`, `0x8001AE74`) — Dialogue, Menus, Save/Load, Descriptions, News

- **Entry point:** `0x8001AE74(a0=be_ptr, a1=out_4bpp_buf, a2=le_sjis_u16)`
  - If `a2 == 0`: reads 2 bytes big-endian from `a0` (`(a0[0] << 8) | a0[1]`). Used by the dialogue engine (`0x8001ADA4`).
  - If `a2 != 0`: uses `a2` directly as a 16-bit Shift-JIS code. Used by all fixed-width LE-SJIS drawers.
  - Special codes:
    - `0x8140` (`　`) and `0x8754` (`Ⅰ`): fills `a1` with 128 zero bytes (blank 16×16 glyph) and returns.
    - `0x819D` (`●`): remapped to `0x819B` (`○`).
    - `0x8187` (`∞`, originally `‰`): bypasses BIOS and renders a custom 15×15 1bpp **heart (`♥`)** bitmap stored at
      EXE `0x800A8BE4` (file `0x0993E4`). **verified** by decoding the bitmap.
- **BIOS lookup:** calls `0x8009A088(sjis)` -> PsyQ `Krom2RawAdd` (`B0:51` at `0x8009B388`), returning a pointer to the
  PS1 BIOS 15×15 1bpp glyph (30 bytes, big-endian 16-bit rows).
- **Rasterizer (`0x8001AF64..0x8001B018`):** expands the 15×15 1bpp bitmap into a 16×16 8bpp scratch buffer at
  `0x1F800300` (scratchpad RAM!) with color `*(u8*)0x800E25AB` and a 1-pixel right+down drop shadow in color
  `*(u8*)0x800E25AB - 1` (`$s3`), then packs pairs of pixels into 128 bytes (`0x80`) of 4bpp pixels at `$a1`.
- **VRAM upload:** callers upload each 16×16 4bpp glyph (`w=4` halfwords, `h=16`) via `LoadImage` (`0x80095EE0`) into
  VRAM glyph slots:
  - Dialogue box (`0x8001ADA4`, `0x8001BB2C`): VRAM `(0x3C0 + col*4, 0x60 + row*16)`, **16 cells per row** (`col` wraps
    at `0x10` in `0x8001AE0C`!).
  - Save/Load / News / Descriptions (`0x8002265C`, `0x800252AC`, `0x800272E8`, `0x80027BA0`, `0x80042FB0`): VRAM
    `(0x300 + (idx % 16)*4, 0x20 + (idx // 16)*16)` (or `idx % 10` for 10-char news titles in `0x80027BA0`).

### All 7 callers of `0x8001AE74` (**verified** — complete xref list)

| Caller | Mode | Source | VRAM target |
|---|---|---|---|
| `0x8001ADA4` | BE (`a2=0`) | Active dialogue script (`0x800DF500`) | `(0x3C0 + col*4, 0x60 + row*16)` (16 cols) |
| `0x8001BB2C` | LE (`a2=char`) | Name tokens (`★X` from `0x800E06F8`) inside dialogue | `(0x3C0 + col*4, 0x60 + row*16)` (16 cols) |
| `0x8002265C` | LE (`lhu`) | News Market article body (`0x80168A14`, 90 chars) | `(0x300 + col*4, 0x20 + row*16)` |
| `0x800252AC` | LE (`lhu`) | News Market article body (`0x80168A14`, 90 chars) | `(0x300 + col*4, 0x20 + row*16)` |
| `0x800272E8` | LE (`lhu`) | Save/Load messages (`0x800B8068` 36 chars; `0x80168000` 54 chars) | `(0x300 + col*4, 0x20 + row*16)` |
| `0x80027BA0` | LE (`lhu`) | News Market 7-row title list (`0x80168000`, 7×10 = 70 chars) | `(0x300 + (i%10)*4, (i//10)*16)` |
| `0x80042FB0` | LE (`lhu`) | Town location descs (`0x800ADD10`, 16 chars) & Item/Part descs (`0x80168000`, 35 chars) | `(0x300 + base + col*4, (row + row_base)*16)` |

### Phase 5 English font strategy (for `0x8001AE74`)

Because **every single BIOS-rendered string in the game funnels through ONE routine (`0x8001AE74`)** that rasterizes
each 16×16 4bpp tile into `0x1F800300`, we have an ideal, low-risk hook point:
- **Option A (Half-width 2-letters-per-cell / Digraphs in `0x8001AE74`):** Since each cell is 16×16 (15×15 ink + 1 px
  shadow), two 7×15 (or 6×15 + 1 px shadow = 7 px) narrow English letters fit cleanly into a single 16×16 cell! That
  **instantly doubles capacity** across EVERY dialogue box (16 -> 32 chars/row), town description (16 -> 32 chars),
  item description (35 -> 70 chars), save/load box (36/54 -> 72/108 chars), and news article (10/90 -> 20/180 chars)
  **without touching a single sprite/polygon layout or VRAM coordinate**, AND keeps every fixed-width buffer length
  unchanged! (Note: remember `pipeline.md` §Marker: handle odd-length player/Tapler names cleanly with a half-width pad
  or pair-joining.)
- **Option B (True VWF):** possible if we also patch the GPU sprite advance widths for all 7 VRAM consumers, or render
  a proportional line into the 16-tile row strip in VRAM. Worth comparing against Option A in Phase 5!

## 2. Custom 1-Byte Sprite Bitmap Font (`e1_s57` + `0x800C17CC`) — Items, Parts, Skills, Battle, Name Entry

- **Glyph atlas:** `CDIMG.BIN` `entry[1]+57` (sec `2219`, 65,536 B decompressed = 512×256 4bpp, uploaded to VRAM
  `(832, 0)` at boot).
  - Top-left quadrant (`256×128`): **248 glyphs** (8×16 px or 8×14 px cells, 32 columns × 8 rows) containing hiragana,
    punctuation, katakana, **full uppercase `A-Z` (`0xBA..0xD3`), full lowercase `a-z` (`0xD4..0xED`), and digits `0-9`
    (`0xEE..0xF7`)** ALREADY PRESENT IN THE ORIGINAL GAME!
  - Bottom-right of `e1_s57` also contains a smaller 8×8 kana/alphanumeric sprite font.
- **Mapping table:** EXE `0x800C17CC` (file `0x0B1FCC`, 248 × `uint16` LE-SJIS). `0x00` = space (`0x8280`),
  `0x01..0x50` = `あ..ん`, `0x5E..0xAD` = `ア..ン`, `0xBA..0xD3` = `Ａ..Ｚ`, `0xD4..0xED` = `ａ..ｚ`,
  `0xEE..0xF7` = `０..９`.
- **Rendering:** strings are 1-byte indices (`0x00..0xF7`), rendered as hardware sprites by writing `0xF000 + byte`
  into the 24-byte sprite table at `0x800EB53C` (via helper `0x8002FD90` or inline loops). `0x8004303C` converts a
  Shift-JIS u16 back to `0xF000 + index`.
- **English readiness:** `A-Z`, `a-z`, `0-9`, and common punctuation are **already in the font**! In Phase 5 we only
  need to check glyph spacing/widths (each cell is 8 px wide, so 10-byte fixed item/part names give 10 chars by default
  — verify in Phase 5 whether we should widen the 10-char sprite slot count or add a narrower/2-char or scrolling option
  for longer English item/part names so we avoid abbreviations per D4).
