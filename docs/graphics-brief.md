# Graphics brief - The Airs (PS1)

You redraw Japanese lettering inside texture sheets as English, by writing one table per sheet: `gfx/<name>.tsv`. You never
paint pixels by hand and never edit `tools/`, `docs/` or `glossary.md`. Work only on the sheets named in your dispatch.

## Files
- Originals: `work/gfx/jp/<name>.png` (indexed: 4bpp sheets show the palette index as grey, index x 17; never edit).
- What each sheet says and where it is used: `docs/re/graphics.md`. Screens it appears on: `work/states/*.png` (look at them).
- `work/gfx/rects/<page>.txt`: rectangles the game really cuts out of a VRAM page, `page u v w h scene(x,y)`, from savestates.
  Not complete: a label not listed there was just not on screen. The dispatch says which page and offset a sheet has.
- Examples to copy: `gfx/clock.tsv`, `gfx/townmenu.tsv`, `gfx/town_haiso.tsv`.

## The table
The header of `tools/gfx.py` gives columns and styles. One row per label: the box, the Japanese, the English, the style.
- **The box is the rectangle the game cuts out** (rects file). Without one: the Japanese ink widened to the 8 px grid, never into a
  neighbour. English that leaves the box is cut off in the game, so it has to fit.
- Neighbours in one row of a sheet can be different sprites that touch each other: split them where the meaning splits.
- A phrase drawn one character per sprite (32x32 battle words) stays one box per character: spread the English over
  the same number of boxes, letter spacing even.
- Keep icons, frames, digits, English and the font glyphs (never touch the 8x8 and 12x12 font areas).
- Two-tone letters: take the main ink with `ink=`, the rim or shade with `outline=` or `shadow=`. Read indices with `pixels`.
  Lettering over a flat or striped plate: set `bg=`; over artwork: `from=X,Y` copies a clean patch of the same size.
- Rows must have the same number of tab-separated columns; put a style in every row (`align=l` if nothing else).

## Wording
- `glossary.md` is binding. Same wording as the text next to it in the game: search `work/tl/*.out.tsv` and `script/*.json`.
- Full words, no abbreviations, unless the Japanese itself is an abbreviation or the word can't fit at `size=small`; then pick a
  shorter full word first (Exit, Swap, Time). Report every abbreviation as `SHORT:`.
- Stats: 俊敏度 agility, 熟練度 skill, 精神力 willpower, 直感力 intuition, 覚醒度 awakening, 運 luck, 硬度 hardness,
  機動性 handling, 重量 weight, 馬力 horsepower, 最高速 top speed. Labels start with a capital.

## Check
1. `python -X utf8 tools/gfx.py render <name>` prints OK.
2. `python -X utf8 tools/gfx.py view <name> X Y W H ZOOM <scratch>.png --en`, open the picture and look: every label readable,
   centred like its neighbours, nothing Japanese left, no icon damaged. Views up to about 1000 px wide.

## Report (only this)
Sheets done and rows per sheet; lines `SHORT:`, `UNSURE: name x,y - note`, `KEPT: name x,y - why`. No other prose.
