# Visual-QA reviewer brief - The Airs (PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 C:/Users/Nathan/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out work/qa/vqa_scratch/<your chunk>/crop.png` and read that.
- When something looks wrong, compare with the JP twin on the right (when paired EN|JP) or under `work/qa/tour_jp/`. If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale.

## Judge
An `issue` is any of:
- Japanese still visible (except the intentional cases listed under Standing non-bugs below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout defects: a cursor or icon covering a letter; two choices joined on one line or under one cursor; a page whose
  first row is blank; text left over from the previous entry or screen (a name plate or line end not erased); a credits
  or list line cut at a page edge; Japanese pixels left beside English;
- a list whose entries open a detail view (mail/news, item description, calendar event) with no opened entry on the sheet
  (except dedicated list-only sheets paired with their detail-view sheet);
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- **D11 (Opening movie `LOOP.STR`)**: the opening movie's original Japanese title cards and flashing words stay as art over
  the picture, with English captions in the black bar below them;
- **D14 (Name Entry)**: opens on the ABC tab by default; pressing L1 switches to Hiragana / Katakana tabs (those tabs keep
  their Japanese keyboard characters intentionally, while the tab labels `Hiragana`, `Katakana`, `ABC` and button legend
  `○SELECT ×DELETE △DEFAULT □RANDOM START:OK` are English);
- **Stress saves**: `WWWWWW` / `MMMMMM` / `A` / `I` / `W` / `M` are intentional stress-test player/companion/craft names
  used to verify worst-case width and 1-letter name formatting;
- **Battle panel probes (`panel_*`, `hud_g7`)**: synthetic debug overlays on a battle frame to verify rare battle labels
  (`Air:`, `Item:`, `LEVEL UP!!`, `GP up:`, `God Skill:`, `No room left!`, `Retire`, weapon attacks, battle God Skills,
  and all G7 HUD status/banner sprites); minor overlap with the underlying battle background or sky dialogue box is normal
  for the probe harness as long as every label itself is legible, unclipped, and properly formatted;
- **Museum (`museum`)**: `Coming Soon` placeholders and 3D model wireframe/turntable background match the original;
- **Remaining constrained abbreviations (D4)**: `F.Under` (front under), `R/L/U` (Right/Left/Under), `d/h/m` (days/hours/minutes),
  `mo.` (month), `W/E/A/L` (Water/Earth/Air/Light month initials), `S/G/Sh` (Single/Group/Shot), `No.` (Number) are
  constrained by adjacent icons/columns in the original layout;
- **Runtime name tokens (`★`)**: player, companion, and craft names inserted dynamically in dialogue (`Tigaro`, `Airan`,
  `Picky`, `Tapler`, or custom Name Entry names) intentionally render at 1 full-width BIOS cell per character (matching
  `docs/re/font.md` and `docs/boxes.tsv`, because players may enter Hiragana, Katakana, or English in Name Entry);
- **Upgraded/tuned part suffix (`+`)**: `+` (e.g., `Tiny Shell+`) is the intentional English equivalent of the original
  Japanese orange `R` (`改`) glyph in shop/equip lists;
- **Pointing-hand cursor blink**: the hand cursor in shop and menu lists blinks every ~16 frames in both original and EN;
- **Wrapped-line indentation**: the English dialogue formatter normalizes leading whitespace after line breaks (so repeated
  calls like `"Hey... / Hey..."` left-align cleanly at the text margin);
- **World-map 256 px wrap seam (`map_48` South Island)**: `South Island` straddles the original 256 px texture seam, so
  `South` and `Island` sit on opposite sides of column 256 with a few pixels of plate margin on the right;
- **Original English help-bar art**: `○NEXT STATUS ×MAIN MENU / ↑↓GODSKILL COMMAND SCROLL` at the top of the Status
  screen is untouched original English text from the Japanese disc.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
