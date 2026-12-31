# The Airs English translation

Unofficial English fan translation of **The Airs** (PlayStation, Victor Interactive Software, 1999, `SLPS-01916`): the
source text, graphics, engine patches, and tools that build the release patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card (`.mcd`) or screenshot helps most.

## Translation status

| Part | Status |
|---|---|
| Main script & events (2,532 scripts, 24,508 entries) | Translated, reviewed, and 100% text-covered |
| Menus, shops, items, God Skills, News, Calendar, battles | Translated (custom proportional strip & paired-ASCII engines) |
| Graphics text (29 textures: title, banners, HUD, maps, museum) | Redrawn in English |
| Name entry | Translated (`ABC` default; `L1` switches to Hiragana/Katakana) |
| FMV movies (`S1`, `S3`, `S4`, `S6_1`, `S6_2`, `LOOP`) | English subtitles & clean logo (`LOOP` title cards captioned in black bar) |
| Ending credits (`ROLE.STR`) | Original English staff roll |
| Emulator QA & agent playtest | Passed (PCSX-Redux QA fork, SCPH-5500 BIOS) |

## Target disc image

- **Base dump:** `rom/Airs, The (Japan).bin` (Redump track 01, Mode 2/2352)
  - Size: `727,466,544` bytes
  - CRC32: `7454EE10`
  - MD5: `dcdba27d539c55d5d1aafed8e9385333`
  - SHA-1: `c7a5704df2d0ff3ea3dbc890204d0bf3ef8183d3`
- **Cold-boot note:** Always cold-boot the patched image; do not load savestates taken from the Japanese disc or an
  earlier build.
- **Tested in:** PCSX-Redux (`qa-3` QA fork with SCPH-5500 BIOS).

## Known issues & design notes

- Opening attract movie (`LOOP.STR`): stylized Japanese title cards and flashing words stay as art over the footage,
  with English captions in the bottom black bar (`docs/decisions.md` D11/D12).
- Name Entry opens on the `ABC` tab by default (`L1` switches to Hiragana/Katakana; D14). Custom/default names inserted
  in dialogue render at 1 full-width cell per character so English and kana names both work cleanly.
- Constrained icon-adjacent labels use short forms (`F.Under`, `R/L/U`, `d/h/m`, `mo.`, `W/E/A/L`, `S/G/Sh`, `No.`), and
  tuned parts use `+` for the original `改` suffix.
- A few jokes about the 13-year-old protagonists' bodies were lightly toned down (D10).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Redrawn English graphics overlays and movie logo masks. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, narrow strips, movies, lint, QA tour, release. |
| `tests/` | unittest suite, run by `tools/check.py`. |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/airs-the-en
cd airs-the-en
# copy your dump to: rom/Airs, The (Japan).bin
#   (727,466,544 bytes, SHA-1 c7a5704df2d0ff3ea3dbc890204d0bf3ef8183d3; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/airs_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits & Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Victor Interactive Software's and is
included only so the translation can be checked against it. *The Airs* is (c) 1999 Victor Interactive Software; this
project is unofficial and not affiliated with them. Do not share pre-patched ROMs or disc images.

The translation was made with extensive AI assistance (Claude by Anthropic and Gemini by Google). Corrections are very
welcome.
