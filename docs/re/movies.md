# Movies (STR) and their burned-in text

The phase-1 survey called the movies free of Japanese after looking at a few frames. That was wrong: five story movies have
subtitles burned into the black bar, and the opening has title art over the picture.

| Movie | Frames | Japanese text | English |
|---|---|---|---|
| `S1` prologue | 2,038 | 31 subtitle lines; `エアーズ` in the moving logo | subtitles replaced; `エアーズ` painted out (D12) |
| `S3` race start | 468 | 6 lines | replaced |
| `S4` shooting stars | 436 | 4 lines | replaced |
| `S6_1` (= `S777`) finale | 3,044 | 57 lines | replaced |
| `S6_2` ending | 2,276 | 48 lines, plus the scream that shrinks away | replaced |
| `LOOP` opening | 1,568 | 8 title cards and 16 words flashing over the picture; `エアーズ` in the logo | 24 captions in the black bar (D11); `エアーズ` painted out (D12) |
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
scream), Japanese, English. `tools/movies.py` re-encodes only the macroblocks that hold text or the logo's katakana; the rest
of the picture keeps its exact bits. Where a frame has no spare room (some of `LOOP`), the finest detail of its busiest blocks is dropped.

`python -X utf8 tools/movies.py --strs work/fmv/en` writes the movies for viewing with ffmpeg (`-f psxstr`).
**Verified** in PCSX-Redux: the opening (idle at the title) and the prologue (New Game) play in sync without artefacts. The
other four are only checked through ffmpeg; phase 8 must watch them.

The word tumbling over `LOOP` frames 722-734 is 繁殖 "Breeding": turn frames 729-731 a quarter counterclockwise. All 24
elements (8 cards, 16 words) have captions.

**The logo.** `S1` frames 759-866 and `LOOP` 297-401 show a small green `エアーズ` across THE AIRS, as the title screen did.
`gfx/movies/logo_<movie>.png` holds the replacement pixels (alpha = replaced; box and frames in `LOGO` of `tools/movies.py`),
drawn once from the movies' own frames: letters from `S1` 758 (before the katakana appears), the rim from frames 799-836 where
the growing katakana uncovers it, gaps from the redrawn title screen, the sky tracked back from `S1` 868, and in `LOOP` the same
logo scaled over what shows through. `LOOP` 298-302 (the logo fades in over a passing plane) are slightly smeared there.

`tools/movies.py` refuses captions that overlap on the same line and frame (`tests/test_movies.py`).

**Phase 7:** `build.py` must call `movies.install(OUT)` after `disc.repack`.
