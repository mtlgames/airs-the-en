# Movies (STR) and their burned-in text

The phase-1 survey called the movies free of Japanese after looking at a few frames. That was wrong: five story movies have
subtitles burned into the black bar, and the opening has title art over the picture.

| Movie | Frames | Japanese text | English |
|---|---|---|---|
| `S1` prologue | 2,038 | 31 subtitle lines; `エアーズ` in the moving logo | subtitles replaced; logo kept (D11) |
| `S3` race start | 468 | 6 lines | replaced |
| `S4` shooting stars | 436 | 4 lines | replaced |
| `S6_1` (= `S777`) finale | 3,044 | 57 lines | replaced |
| `S6_2` ending | 2,276 | 48 lines, plus the scream that shrinks away | replaced |
| `LOOP` opening | 1,568 | 8 title cards and 16 words flashing over the picture; `エアーズ` in the logo | 23 captions in the black bar (D11); the 16th word, white and scrambled (frames 722-734), is **unread and has no caption**: open exception, see below |
| `ROLE` staff roll | 2,967 | none seen in a frame every 10 s | - |

`ALLMOV.STR` (sector 23) is S1, S3, S4, S6_1, S6_2, S6_2 end to end and `S777.STR` is S6_1 again (**verified**: same sector
data), so each change goes in two or three places. No movie or XA file has speech (**verified** as far as Whisper large-v3 goes: only its stock phrases for
silence and music come back, while a spoken control clip is recognised).

## Format (**verified**: every parsed frame gives back its header word and bytes, `tests/test_movies.py`)
- 320x240, 15 fps, STR version 2. Sector user data: 32-byte header (`60 01 01 80`, chunk, chunks, frame from 1, frame bytes,
  width, height, then a copy of the first 8 bitstream bytes), 2,016 bytes of frame.
- Bitstream header: decoder output size in 32-bit words rounded up to 32, `0x3800`, quantiser scale, version. 16-bit
  little-endian words, first bit highest. 300 macroblocks, down each column first; Cr, Cb, 4 Y. DC is 10 absolute bits, AC the
  MPEG-1 codes, `000001` + 6-bit run + 10-bit level as escape, `10` ends a block, `0111111111` ends the frame.
- The picture fills rows 36-176 or so; subtitle lines stand at rows 187 and 202. Blasts bleed down to row 182.

## How the English goes in
`tbl/movies.tsv` has one row per piece of text: movie, first frame, first full-brightness frame, last full frame, last frame
(counted from 0, measured on the original's fades), line 1 or 2, x (`c` centred, `+` after the row above, `fit` the shrinking
scream), Japanese, English. `tools/movies.py` re-encodes only the macroblocks that hold text; the picture keeps its exact
bits. Where a frame has no spare room (some of `LOOP`), the finest detail of its busiest blocks is dropped.

`python -X utf8 tools/movies.py --strs work/fmv/en` writes the movies for viewing with ffmpeg (`-f psxstr`).
**Verified** in PCSX-Redux: the opening (idle at the title) and the prologue (New Game) play in sync without artefacts. The
other four are only checked through ffmpeg; phase 8 must watch them.

**Unread word (D12, waiting on the owner):** two white brush kanji tumble over `LOOP` frames 722-734 in loose, rotating copies and
never settle into a word. Enlarged, rotated and contrast-raised frames were read by two readers: codex's best guess was 軌道
"trajectory" at 25% (second kanji perhaps 直 or 値), the other had none. Faint outline letters behind the plane in frames 727-734
are unreadable too. All other 23 elements (8 cards, 15 words) have captions.

`tools/movies.py` refuses captions that overlap on the same line and frame (`tests/test_movies.py`).

**Phase 7:** `build.py` must call `movies.install(OUT)` after `disc.repack`.
