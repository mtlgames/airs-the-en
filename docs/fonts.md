# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` | Original pixel alphabet drawn for this project | MIT, same as repo | yes | English pairs in dialogue and LE text | Six ink columns, 9 design rows expanded to a 16-byte glyph |
| `tools/pixelfont.py` | Original narrow pixel alphabet drawn for this project | MIT, same as repo | yes | Redrawn graphics labels, movie subtitles | 9 design rows in three heights |

The sprite alphabet stays in the original disc. The name and symbol fallback uses the running
console's BIOS. The patch needs no glyphs copied from that BIOS.
