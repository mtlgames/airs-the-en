"""Textures with Japanese lettering (docs/re/graphics.md): read them from the original disc and redraw them in English.

    python -X utf8 tools/gfx.py extract         work/gfx/jp/<name>.png for every texture (palette index in 4bpp, shown as grey)
    python -X utf8 tools/gfx.py render [name..] gfx/<name>.tsv drawn over the original -> gfx/out/<name>.png
    python -X utf8 tools/gfx.py check [name..]  nothing changed outside the rows' boxes, and every box is redrawn

gfx/<name>.tsv: x, y, w, h (the box cleared and redrawn), jp, en, style (key of STYLES, optional overrides k=v)."""
import struct
import sys

from PIL import Image

import build
import check_rom
import disc
import lzss

ROOT = check_rom.ROOT
JP, OUT, ROWS = ROOT / "work/gfx/jp", ROOT / "gfx/out", ROOT / "gfx"


class Texture:
    """name, size, and where the bytes are: [(file, offset)] of every identical copy. packed: an LZSS stream."""

    def __init__(self, name, width, height, bpp, places, packed=True, clut=None):
        self.name, self.width, self.height, self.bpp = name, width, height, bpp
        self.places, self.packed, self.clut = places, packed, clut


def entry(files, index):
    """(start in CDIMG, loader commands) of one CDIMG entry (table at EXE 0xA676C)."""
    words = struct.unpack_from("<16I", files[disc.EXE], 0xA676C + 64 * index)
    return ((words[0] & 0xFFFFF) - disc.CDIMG.lba) * disc.DATA, words[2::2]


def textures(files):
    img, exe = disc.CDIMG, disc.EXE

    def at(index, sector):
        return img, entry(files, index)[0] + sector * disc.DATA

    screens = entry(files, 97)[0]
    subs = struct.unpack_from("<7I", files[img], screens)

    def screen(n):
        return [(img, screens + 0x80 + subs[n])]

    found = [
        Texture("title", 320, 240, 8, screen(0), clut=0),
        Texture("status", 512, 256, 4, [at(1, 57)]),
        Texture("townmenu", 256, 256, 4, [at(1, 69)]),
        Texture("garage", 256, 136, 4, [(exe, 0x9CB78)]),
        Texture("race", 512, 256, 4, [at(i, 0) for i in range(2, 33, 2)]),
        Texture("clock", 256, 256, 4, [(img, last_page(files, i)) for i in range(2, 33, 2)]),
        Texture("hud", 512, 256, 4, [at(i, 80) for i in range(34, 47, 2)]),
        Texture("keyconfig", 256, 248, 4, screen(5)),
        Texture("museum", 320, 240, 8, screen(6), clut=0),
    ]
    banners = {"welcand": [(2, 114), (30, 109), (32, 114)], "haiso": [(4, 111)], "shanchen": [(6, 108)],
               "lafran": [(8, 106)], "ashepka": [(10, 110)], "south": [(12, 107)], "biara": [(14, 109)],
               "yapunya": [(16, 108)], "annasend": [(18, 107)], "clausia": [(20, 105)], "roppand": [(22, 107)],
               "house": [(24, 92)], "starsia": [(26, 108)], "fortress": [(28, 109)]}
    found += [Texture(f"town_{k}", 256, 48, 4, [at(*p) for p in v]) for k, v in banners.items()]
    found += [Texture(f"map_{n}", 256, 216, 8, [(img, (sector - 2) * disc.DATA)], packed=False, clut=0xD800)
              for n, sector in zip(range(47, 53), range(1542, 1700, 28))]
    return found


def last_page(files, index):
    start, commands = entry(files, index)
    return start + max(c >> 16 for c in commands if c and c >> 28 == 0) * disc.DATA


def raw(files, texture):
    """The texture's bytes; every copy must hold the same ones."""
    size = texture.width * texture.height * texture.bpp // 8 + (512 if texture.clut is not None else 0)
    seen = set()
    for file, offset in texture.places:
        data = lzss.decompress(files[file], offset)[0] if texture.packed else bytes(files[file][offset:offset + size])
        seen.add(bytes(data))
    if len(seen) != 1:
        raise ValueError(f"{texture.name}: {len(seen)} different copies")
    data = seen.pop()
    if texture.packed and texture.bpp == 4:  # banner sheets have one to three rows of 16
        texture.height = min(texture.height, len(data) * 2 // texture.width)
        size = texture.width * texture.height // 2
    if len(data) < size:
        raise ValueError(f"{texture.name}: {len(data)} bytes, expected {size}")
    return data


def rgb(clut):
    """PS1 15-bit colours -> a flat RGB list."""
    out = []
    for value in struct.unpack("<256H", clut):
        out += [(value >> shift & 31) * 255 // 31 for shift in (0, 5, 10)]
    return out


def picture(texture, data):
    """Indexed image; 4bpp pages have no fixed palette, so their indices are shown as grey."""
    count = texture.width * texture.height
    if texture.bpp == 4:
        pixels = bytes(v for b in data[:count // 2] for v in (b & 15, b >> 4))
        palette = [v for i in range(256) for v in [min(i, 15) * 17] * 3]
    elif texture.clut:
        pixels, palette = data[:count], rgb(data[texture.clut:texture.clut + 512])
    else:
        pixels, palette = data[512:512 + count], rgb(data[:512])
    image = Image.frombytes("P", (texture.width, texture.height), pixels)
    image.putpalette(palette)
    return image


def main(argv):
    files = disc.unpack(build.ROM)
    if argv[:1] == ["extract"]:
        JP.mkdir(parents=True, exist_ok=True)
        for texture in textures(files):
            try:
                data = raw(files, texture)
            except ValueError as e:
                print("FAIL", e)
                continue
            picture(texture, data).save(JP / f"{texture.name}.png")
            print(texture.name, len(data), len(texture.places))
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
