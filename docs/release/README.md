# The Airs (PS1) - English Fan Translation v{VERSION}

Unofficial English fan translation of **The Airs** (PlayStation, Victor Interactive Software, 1999, `SLPS-01916`).
This archive contains an xdelta3 patch only — no game data or pre-patched disc images are included.

## Target Disc Image

Apply the `.xdelta` patch to your own clean `.bin` dump of the Japanese disc (keep your original `.cue` file, or point
it at the patched `.bin`):

- **Base image (Redump: `Airs, The (Japan).bin`):**
  `{BASE}`
  (MD5 `dcdba27d539c55d5d1aafed8e9385333`)
- **Patched image:**
  `{PATCHED}`

### How to Patch

Using **Delta Patcher** (GUI), **RomPatcher.js** (web), or `xdelta3` CLI:

```sh
xdelta3 -d -s "Airs, The (Japan).bin" "TheAirs_EN_v{VERSION}.xdelta" "Airs, The (EN).bin"
```

Create a matching `.cue` file if needed:

```
FILE "Airs, The (EN).bin" BINARY
  TRACK 01 MODE2/2352
    INDEX 01 00:00:00
```

## Important Notes

- **Cold boot required:** Do not load savestates created on the original Japanese disc or an earlier patch version.
  In-game memory-card saves (`.mcd`) work, though character/craft names already saved inside an older Japanese save file
  keep the names stored in that save slot.
- **Tested emulator:** PCSX-Redux (QA fork `qa-3`, SCPH-5500 Japanese BIOS).

## Translation Status

| Part | Status |
|---|---|
| Main dialogue & events (2,532 scripts, 24,508 entries) | 100% translated and reviewed |
| Menus, shops, items, God Skills, News, Calendar, battles | 100% translated (proportional narrow strip engine) |
| Graphics text (title, town banners, HUD, world map, shops, museum) | 100% redrawn in English |
| Name entry | Translated (`ABC` tab default; `L1` still switches to Hiragana/Katakana) |
| FMV movies (`S1`, `S3`, `S4`, `S6_1`, `S6_2`, `LOOP`) | Burned-in subtitles replaced in English; `エアーズ` removed from moving logo |
| Ending credits (`ROLE.STR`) | Original English staff roll |

## Known Issues & Design Notes

- **Opening attract movie (`LOOP.STR`):** The original stylized Japanese title cards and flashing words remain as art
  over the footage, with English captions added in the bottom black bar.
- **Name Entry:** Opens on the English `ABC` tab by default; pressing `L1` switches to the original Hiragana and
  Katakana tabs (kept so players can still enter Japanese names if desired). Names inserted into dialogue boxes render at
  one full-width cell per character to support both English and kana entries.
- **Constrained UI labels:** A few compact table headers next to icons use short labels (`F.Under`, `R/L/U`, `d/h/m`,
  `mo.`, `W/E/A/L`, `S/G/Sh`, `No.`), and tuned parts use `+` in place of the original orange `改` glyph.
- **Tone adjustments:** A small number of dialogue gags involving the 13-year-old protagonists' bodies were lightly toned
  down while preserving the comedy.

## Credits & Disclosure

- **Original game:** *The Airs* (c) 1999 Victor Interactive Software / Nexece. This fan translation is unofficial and
  not affiliated with the copyright holders.
- **Fonts:** Custom pixel alphabets drawn for this project (MIT licence); no copyrighted BIOS glyphs are included in the
  patch.
- **AI assistance:** This translation and reverse-engineering toolchain were created with extensive AI assistance
  (Claude by Anthropic and Gemini by Google). Bug reports and wording corrections are very welcome at the project
  repository.
- **Do not share or distribute pre-patched ROMs or disc images.**
