"""The four default names in their six one-byte slots (docs/re/font.md, Default names).

    python -X utf8 tools/names.py     build/airs_names.bin + .cue: the original with the English letters, the redrawn
                                      menu font and the default names, to check the name entry and the dialogue

A name longer than six letters uses menu-font glyphs that hold two letters each. The game copies the glyph numbers to the
menus and their words from its glyph table to the dialogue, and saves both, so names typed by the player are untouched.
The craft is offered as the hero's name + Jr (tools/asm/names.asm): Tigaro Jr."""
import json
import struct
import subprocess

import build
import disc
from check_rom import ROOT

SLOTS = 6
# Two letters -> glyph of the menu font. The marks there (、 。 ‥ 「 」 ＋) are on no keyboard page, in no English table and in
# no code (docs/re/font.md). gfx/status.tsv draws the letters.
PAIRS = {"Jr": 0x51, "Ti": 0x52, "Ta": 0x57, "pl": 0x5C, "ga": 0xAE, "ro": 0xB5}
MARKS = {" ": 0, "-": 0x53, "~": 0x54, "!": 0x55, "?": 0x56, "/": 0x5B}
GLYPH_WORDS = 0xB1FCC  # file offset of the glyph -> Shift-JIS table, 800C17CC
PATCHED = ((0x3452C, 0x28), (0xABF00, 0x100))  # file offsets and sizes names.asm writes: 80043D2C, 800BB700


def glyphs(text):
    """The glyph numbers of a name: single letters if they fit, else the pairs wherever there is one."""
    out, paired = [], len(text) > SLOTS
    while text:
        size = 2 if paired and text[:2] in PAIRS else 1
        c = text[0]
        if size == 2:
            out.append(PAIRS[text[:2]])
        elif c in MARKS:
            out.append(MARKS[c])
        elif c.isascii() and c.isalnum():
            out.append(0xBA + ord(c) - 65 if c.isupper() else 0xD4 + ord(c) - 97 if c.islower() else 0xEE + int(c))
        else:
            raise ValueError(f"no glyph for {c!r}")
        text = text[size:]
    return out


def encode(text):
    out = bytes(glyphs(text))
    if len(out) > SLOTS:
        raise ValueError(f"{text!r} needs {len(out)} glyphs, a name slot holds {SLOTS}")
    return out.ljust(SLOTS, b"\0")


def install(exe):
    """Default names, the words of the pair glyphs (pairs.asm draws them as two letters) and the craft's default. After
    markers.install_font, whose letters end where names.asm starts."""
    start, size = PATCHED[1]
    if any(exe[start:start + size]):
        raise ValueError("the space of names.asm is in use")
    for pair, glyph in PAIRS.items():
        struct.pack_into("<H", exe, GLYPH_WORDS + 2 * glyph, ord(pair[0]) << 8 | ord(pair[1]))
    doc = json.loads((ROOT / "script/defaults.json").read_text(encoding="utf-8"))
    for e in doc["entries"]:
        exe[doc["offset"] + e["offset"]:doc["offset"] + e["offset"] + SLOTS] = encode(e["en"])
    before, temp = bytes(exe), build.OUT.with_name("names.exe")
    temp.write_bytes(before)
    glyph_names = [word for pair in ("Ti", "ga", "ro", "Jr") for word in ("-equ", f"GLYPH_{pair.upper()}", str(PAIRS[pair]))]
    subprocess.run([ROOT / "tools/armips/armips.exe", "tools/asm/names.asm", "-erroronwarning", *glyph_names],
                   cwd=ROOT, check=True)
    exe[:] = temp.read_bytes()
    kept = bytearray(exe)
    for start, size in PATCHED:
        if kept[start:start + size] == before[start:start + size]:
            raise ValueError("names.asm changed nothing")
        kept[start:start + size] = before[start:start + size]
    if kept != before:
        raise ValueError("names.asm wrote outside its space")


def main():
    import gfx
    import markers
    files = disc.unpack(build.ROM)
    markers.install_font(files[disc.EXE])
    install(files[disc.EXE])
    gfx.install(files, ["status"])
    out = build.OUT.with_name("airs_names.bin")
    disc.repack(build.ROM, out, files)
    out.with_suffix(".cue").write_text(build.CUE.replace(build.OUT.name, out.name), encoding="ascii", newline="\r\n")
    print("built", out)


if __name__ == "__main__":
    main()
