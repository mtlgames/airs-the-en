# Fonts and text rendering

## Phase 5 decision and proof

Use two fixed-width English letters in each BIOS tile. A proportional implementation would have to
change seven callers' upload or sprite logic. The two-letter implementation fits in one existing
EXE gap, needs no new VRAM and doubles capacity while preserving the original typewriter and colors.

- `tools/latin.py` builds 95 original printable ASCII glyphs. Each row leaves two clear low bits
  for the one-pixel shadow and a gutter. `pairs()` pads odd runs by one half-cell. Treat that pad
  as a space when preparing text around controls. Runtime names still use one whole BIOS cell per
  character. Blanks (8280) advance nothing. An odd five-letter name then “-san” is tested with no gap.
- `tools/asm/pairs.asm` redirects the call at 8001AF34. The new lookup and row buffer in
  800BB054..800BB8C3 interleave left/right rows in the byte order expected by 8001AF70.
  Any word outside 2020..7E7E or with either byte outside printable ASCII uses the original path.
  LE fields take swapped pairs. Control bytes, the sprite table and the heart stay on their native paths.
- `python -X utf8 tools/marker_gate.py` rebuilds from the pinned disc, runs armips with warnings
  fatal, cold boots the marker disc, takes the shots listed in `docs/boxes.tsv` and runs the
  skill's boxes.py. Requires Pillow, armips and the same PCSX-Redux setup as the warp tool.
  `--only torture` or `--only menu_news` retakes named shots on the existing build. For battle
  panels first capture `battle_normal` from the same build. Temporary QA tasks in
  `tools/debug/boxprobe.lua` call the game's own drawers at slot 0. They never go in the disc.
- The interpreter test compares each foreground pixel of the ASCII page, both name suffixes,
  four full dialogue rows and a 382-byte three-page stress probe against the source font.
  The page cursor occupies the bottom right tile. Write 32 characters on a normal row **without**
  a following newline, or up to 30 before [n]. The 16th tile increments the row itself. Reserve
  two positions for the choice cursor at the start and two for the page arrow on the last line.
  Fixed text such as descriptions has hand-arranged rows. Pre-wrap and pad each row to its cell count.
- `work/qa/marker/text.tsv` maps three-digit base-36 tags to source IDs, including extra rows
  for shared boxes. Short fragments show the low digits that fit. Fifteen dialogue entries only
  have one literal cell. Their two-digit suffixes are unique within that set. The bitmap JP column uses W
  for each non-ASCII sprite because boxes.py counts kana as two cells. `banks.tsv` records
  actual versus available bytes. Markers are repetitive and say little about final LZSS sizes.
  A green gate proves the sampled layouts, not the fit of future translations or every branch.

### Reaching the smaller fields

- The dock (facility 11) uses action 11 to equip parts. Use `tune_parts` for the actual tuning
  panel. Facility 1 selects 8002B634 through 8002E2D0. The Exit string has ten bytes in storage
  but loses its tail on this screen. The game uses 8-pixel steps, with an extra gap before the price.
- `talk_list` is action 1. `PRESET_MODEL=1` sets story flag 394 hex to select the first preset
  through 800261A0. Name entry Square chooses one of 16 random strings per character.
- In battle, use a state after actor initialization. Level and inventory messages animate in
  before text appears. The probe finishes their slide at the game's target coordinates and
  captures frame 15. Weapon names require the HUD slots allocated by 80076F08 **after**
  equipping attacks. Skill list offset 7 brings a ten-cell label into the five visible rows.
  The result probe adds a weapon drop to check the second rendering of that table.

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

### Default names (phase 6, `tools/names.py`)

- `0x800A71FC`: 4 names × 6 one-byte glyphs (hero, girl, pet, craft). The name entry copies them to `0x800E2560` (halfword
  `0xF000 + glyph` per letter) and their words from the glyph table to `0x800E06F8`, which the dialogue and the save use.
- `Tapler Jr` needs 9 letters in 6 slots, so six marks the game never uses (`、 。 ‥ 「 」 ＋`) are redrawn on the status sheet as
  the pairs `Jr Ti Ta pl ga ro`; their glyph words are two-letter BIOS cells.
- The craft's entry never offers `タプラーＪｒ`: `0x80043CD8` builds hero's first four letters + `Ｊｒ`. `tools/asm/names.asm` (code at
  `0x800BB700`) makes that the hero's whole name + `Jr`: `Tigaro Jr`, `Gran Jr`, and `MaxinJr` for a six-letter hero.
- **Verified** in PCSX-Redux on `build/airs_names.cue` with `tools/debug/shipname.lua`: default, 4-letter and 6-letter hero, and
  the name in dialogue. With all six slots full the cursor hides the sixth on the entry screen; the original does the same.
- **Phase 7:** `build.py` calls `names.install` as part of `tools/insert.py`.

### Narrow proportional bitmap-text strip engine (Phase 7, `tools/strips.py`, `tools/asm/engine_ram.asm`)

To eliminate abbreviations in fixed 4..10-byte bitmap-font tables (`item_names`, `tune`, `menu_skills`, `battle_skills`,
`attacks`, `categories`, `npc`, `characters`, `teams`, `models`, `retire`, `tabs_left`, `tabs_right`, `rewards`,
`level_up`), Phase 7 replaces those strings with 2-byte `[marker, id_lo]` tokens (`markers = 0xF9, 0xFA, 0xB6`;
`id_lo` in `1..254`, never `0x00` or `0xFF`, capacity `762` unique strings; currently `521` used):

- **Resident RAM payload (`build/engine_ram.bin`, ~9.5 KB raw / ~6.3 KB LZSS-packed):**
  - Stored LZSS-compressed in `CDIMG.BIN` `entry[1]+0x20E00..+0x22800` (6,656 B slot after DP-compressed `status`
    texture at `entry[1]+57`, loaded to `0x80198E00` at boot).
  - Unpacked at boot by `boot_unpack` (`0x800BB800`, hooked at `0x80015A64`) into verified-free RAM
    `0x801D1000..0x801D36FF` followed by `FlushCache` (`0x8009B2A8`) and `cache_clear()`.
  - `0x801D3700..0x801D37FF` holds the 16-slot VRAM cache state (`skip_slot`, `shift_flag`, `next_slot`, 16 entries).
- **16 permanently free `80×15` 4bpp VRAM strip slots** (verified zero across all 8 live VRAM dumps and zero overlapping
  descriptors in `0x800A3758`):
  - `tpage 0x07` `y=240` (`u=0, 80, 160`, `vx=448, 468, 488`)
  - `tpage 0x09` `y=240` (`u=0, 80, 160`, `vx=576, 596, 616`)
  - `tpage 0x0A` `y=240` (`u=0, 80, 160`, `vx=640, 660, 680`)
  - `tpage 0x1F` `u=128` (`v=0, 16, 32, 48, 208, 224, 240`, `vx=992`)
  - `POLY_FT4` height is set to `15` (`v=240 + 15 = 255`) so `v1` never wraps 8-bit `uint8` on `y=240` slots (row 15 is
    always blank; `render_strip` draws rows `3..14` using `pixelfont.py` `normal` metrics, ink=15, shadow=14).
- **EXE hooks (`tools/asm/engine_exe.asm`):**
  - `0x800183E4` (`sprite_f000_hook`): intercepts `0xF000+marker` sprites, looks up/rasterizes into the 16-slot VRAM
    ring cache via `LoadImage` + `DrawSync(0)`, skips the paired `id_lo` slot, and sets `shift_flag = 1`.
  - `0x80018584` (`sprite_shift_hook`, preserves `$t0`/`$t1`!): shifts `s5` by `half_w - (xscale >> 2)` so variable-width
    strips stay left-aligned at `x - 4`.
  - `0x80030F3C` (`npc`), `0x80031054` (`categories`), `0x80031760` (`teams1` -> VRAM `0x300,0`), `0x80031908`
    (`teams2` -> VRAM `0x1C0,0x80`): direct `MoveImage`-bypass hooks rasterizing 64×16 strips directly to the target
    VRAM cell while leaving slot 0 (companion/hero runtime names) on the native glyph path.
  - `0x80034B2C` (`fmv_cache_reset`): invalidates the 16-slot cache when FMVs clear VRAM.
- **Name Entry 8×8 legend (`0x800C1CA8`, file `0x0B24A8`, 37 × 6-byte `(0x80xx sid, x<<4, y<<4)` records):**
  - Replaced in place with English (`○SELECT`, `×DELETE`, `△DEFAULT`, `□RANDOM`, `START:OK`) using the existing `0x8000`
    8×8 font (`A..Z = 0x7C..0x95`, `:` = `0x7A`, buttons `0xA4..0xA7`).
- **Additional EXE sprite-record labels & hooks (`tools/insert.py`):**
  - Main menu `バイブレーション` (`0x09E4A8`), occupied save-slot `の月` (`0x013604`/`0x013614`, `" mo."` strip with leading space),
    and race-results checkpoint names (`0x099F38..0x09A15F`) use the narrow-strip `[marker, id_lo]` pool; calendar left-panel
    header (`0x09A8F8`/`0x09A8FC`/`0x09AA98`) reuses `sid 217` (`0x00D9`, `mo.`) from `status.png` and clears `0x801E` (`の`).
  - Calendar event descriptions (`0x09B6B0`, `script/calendar_events.json`): native 1-byte bitmap font (`26×3` chars) plus
    `cal_char_hook` (`0x80023BB0` -> `RAM_ENGINE+0x40`) mapping `0x01..0x03` to `, ' "` drawn at unused `status.png` cells
    `0xF133..0xF135` (`x=224,232,240, y=144`).
  - Name Entry (`0x34668`/`0x34718`) defaults to the ABC tab (page 2), keeping L1 access to Hiragana and Katakana.
  - Phase 8 verification note: verify the 16 VRAM strip slots remain uncorrupted across transitions between towns, sky,
    battle, and world map (or clear `CACHE_SLOTS` on screen loads if any screen overwrites them), and verify race-results
    checkpoint strip centering on screen.
