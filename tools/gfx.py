"""Textures with Japanese lettering (docs/re/graphics.md): read them from the original disc and redraw them in English.

    python -X utf8 tools/gfx.py extract         work/gfx/jp/<name>.png for every texture (palette index in 4bpp, shown as grey)
    python -X utf8 tools/gfx.py render [name..] gfx/<name>.tsv drawn over the original -> gfx/out/<name>.png; fails on text
                                                over its box, overlapping boxes and, with no name, sheets without rows
    python -X utf8 tools/gfx.py view NAME X Y W H ZOOM OUT.png [--en]   enlarged part with a ruler (--en: the redrawn one)
    python -X utf8 tools/gfx.py pixels NAME X Y W H                     its palette indices, in hex

gfx/<name>.tsv: x, y, w, h (the box cleared and redrawn), jp, en, style. Only boxes change. en: [n] starts a line,
"=" keeps the original, "-" only clears. style, space separated: size=small|normal|tall (capitals 7, 9, 11 px) bold
align=l|c|r track=N lead=N dx=N dy=N zoom=N ink=N bg=N outline=N shadow=N (palette indices) from=X,Y (clean background)
warp=TOP>BOTTOM,.. (rebuild straight edges behind the box: their x in the row above it and in the row below it)
tail (two small lines in 16 px: the last pixel row of a p, g or y may be cut off).
render also holds the labels to glossary.md."""
import struct
import sys

from PIL import Image, ImageDraw

import build
import check_rom
import disc
import lzss
import pixelfont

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
        Texture("title", 320, 240, 8, screen(0), clut=320 * 240),
        Texture("status", 512, 256, 4, [at(1, 57)]),
        Texture("townmenu", 256, 256, 4, [at(1, 69)]),
        Texture("garage", 256, 136, 4, [(exe, 0x9CB78)]),
        Texture("race", 512, 256, 4, [at(i, 0) for i in range(2, 33, 2)]),
        Texture("clock", 256, 256, 4, [(img, last_page(files, i)) for i in range(2, 33, 2)]),
        Texture("hud", 512, 256, 4, [at(i, 80) for i in range(34, 47, 2)]),
        Texture("keyconfig", 256, 248, 4, screen(5)),
        Texture("museum", 320, 240, 8, screen(6), clut=320 * 240),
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
    else:
        pixels, palette = data[:count], rgb(data[texture.clut:texture.clut + 512])
    image = Image.frombytes("P", (texture.width, texture.height), pixels)
    image.putpalette(palette)
    return image


def rows(name):
    """[(box, English lines, style dict)] of gfx/<name>.tsv. English "=" keeps the original pixels, "-" only clears."""
    out = []
    for n, line in enumerate((ROWS / f"{name}.tsv").read_text(encoding="utf-8").splitlines(), 1):
        if not line or line.startswith(("#", "x\t")):
            continue
        cells = line.split("\t") + [""]
        if len(cells) < 7:
            raise ValueError(f"{name}.tsv:{n}: want x y w h jp en [style]")
        style = dict(s.split("=", 1) if "=" in s else (s, "1") for s in cells[6].split())
        if unknown := set(style) - STYLES:
            raise ValueError(f"{name}.tsv:{n}: unknown style {sorted(unknown)}")
        out.append((tuple(int(c) for c in cells[:4]), cells[5].split("[n]"), style))
    return out


STYLES = {"size", "bold", "align", "track", "ink", "bg", "outline", "shadow", "from", "dx", "dy", "lead", "zoom",
          "warp", "tail"}


def draw(image, box, text, style):
    """One row: clear the box, then set the text in it, centred top to bottom. Colours are palette indices; by default
    the background is the commonest index on the box's edge and the ink the commonest other one inside."""
    x, y, w, h = box
    px = image.load()
    inside = [px[i, j] for j in range(y, y + h) for i in range(x, x + w)]
    edge = [px[i, j] for j in range(y, y + h) for i in range(x, x + w) if i in (x, x + w - 1) or j in (y, y + h - 1)]
    bg = int(style.get("bg", max(set(edge), key=edge.count)))
    other = [v for v in inside if v != bg] or [bg]
    ink = int(style.get("ink", max(set(other), key=other.count)))
    if text == ["="]:
        return []
    if "warp" in style:  # edges of the art behind, drawn straight from the row above the box to the row below it
        pairs = [tuple(float(v) for v in p.split(">")) for p in style["warp"].split(",")]
        for j in range(y, y + h):
            t = (j - y + 1) / (h + 1)
            row, side = (y - 1, 0) if t < 0.5 else (y + h, 1)
            now = [(a + (b - a) * t, (a, b)[side]) for a, b in pairs]
            for i in range(x, x + w):
                here, there = min(now, key=lambda p: abs(p[0] - i))
                px[i, j] = px[min(max(round(i + there - here), 0), image.width - 1), row]
    elif "from" in style:  # clean background copied from another place of the sheet
        fx, fy = (int(v) for v in style["from"].split(","))
        image.paste(image.crop((fx, fy, fx + w, fy + h)), (x, y))
    else:
        image.paste(bg, (x, y, x + w, y + h))
    if text == ["-"]:
        return []
    size, bold, track = style.get("size", "small"), "bold" in style, int(style.get("track", 1))
    zoom = int(style.get("zoom", 1))
    cap = {"small": 7, "normal": 9, "tall": 11}[size] * zoom
    lead = int(style.get("lead", cap + 2))
    rim = "outline" in style or "shadow" in style
    top = y + (h - cap - lead * (len(text) - 1)) // 2 + int(style.get("dy", 0))
    bad = []
    for n, line in enumerate(text):
        wide = pixelfont.width(line, bold, track) * zoom
        left = {"l": x + ("outline" in style), "c": x + (w - wide) // 2, "r": x + w - wide - rim}[style.get("align", "l")]
        left += int(style.get("dx", 0))
        ink_at = {(left + i * zoom + a, top + n * lead + j * zoom + b) for i, j in pixelfont.pixels(line, size, bold, track)
                  for a in range(zoom) for b in range(zoom)}
        under = {}
        if "shadow" in style:
            under |= {(i + 1, j + 1): int(style["shadow"]) for i, j in ink_at}
        if "outline" in style:
            under |= {(i + a, j + b): int(style["outline"]) for i, j in ink_at for a in (-1, 0, 1) for b in (-1, 0, 1)}
        for (i, j), colour in [*under.items(), *((p, ink) for p in ink_at)]:
            if x <= i < x + w and y <= j < y + h:
                px[i, j] = colour
            elif colour == ink and (i, j) in ink_at and not ("tail" in style and j == y + h):
                bad.append(line)
    return [f"{line!r} does not fit {w}x{h} at {x},{y} ({pixelfont.width(line, bold, track) * zoom} px wide)" for line in dict.fromkeys(bad)]


# Boxes whose lettering touches art that stays, looked at one by one.
NEIGHBOURS = {("garage", (0, 32, 16, 16)): "次の runs into the LV beside it",
              ("status", (352, 160, 8, 8)): "分 touches the next cell's edge; nothing is left beside the m"}


def strays(name, image, table):
    """Boxes too small for the Japanese in them: a stroke leaves the box and doesn't land in another redrawn one."""
    from skill import SKILL
    sys.path.append(f"{SKILL}/scripts")
    import rectcover
    px, wide = list(image.getdata()), image.width
    grid = [px[i:i + wide] for i in range(0, len(px), wide)]
    redrawn = {(i, j) for (x, y, w, h), text, _ in table if text != ["="] for i in range(x, x + w) for j in range(y, y + h)}
    bad = []
    for box, text, _ in table:
        x, y, w, h = box
        left, right, top, bottom, art = rectcover.spill(grid, box)
        if text != ["="] and not art and (name, box) not in NEIGHBOURS and any(
                (i, j) not in redrawn for i in range(x - left, x + w + right) for j in range(y - top, y + h + bottom)):
            bad.append(f"box {box}: the Japanese runs past it: left {left}, right {right}, top {top}, bottom {bottom}")
    return bad


def term_problems(name):
    """Labels whose Japanese holds a glossary term and whose English doesn't, so a sign says what the script says."""
    import batches
    bad, terms = [], batches.glossary()
    for line in (ROWS / f"{name}.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith(("#", "x\t")):
            bad += label_problems(*line.split("\t")[4:6], terms)
    return bad


def label_problems(jp, en, terms):
    import batches
    if en in ("=", "-"):
        return []
    said = " ".join(en.replace("[n]", " ").split()).lower()
    return [f"glossary: {jp} -> {ens[0]}, not {en}" for jps, ens, _ in terms
            if any(batches.has_term(jp, j) for j in jps) and not any(e.lower() in said for e in ens)]


def render(name):
    """Draw gfx/<name>.tsv over the original; returns the problems."""
    image = Image.open(JP / f"{name}.png")
    before, table = image.copy(), rows(name)
    bad = term_problems(name)
    for n, (box, text, style) in enumerate(table):
        x, y, w, h = box
        if x < 0 or y < 0 or x + w > image.width or y + h > image.height:
            bad.append(f"box {box} leaves the sheet")
            continue
        for other, _, _ in table[:n]:
            if x < other[0] + other[2] and other[0] < x + w and y < other[1] + other[3] and other[1] < y + h:
                bad.append(f"box {box} overlaps {other}")
        bad += draw(image, box, text, style)
        if text != ["="] and image.crop((x, y, x + w, y + h)).tobytes() == before.crop((x, y, x + w, y + h)).tobytes():
            bad.append(f"box {box} is unchanged")
    bad += strays(name, before, table)
    OUT.mkdir(parents=True, exist_ok=True)
    image.save(OUT / f"{name}.png")
    return bad


def install(files, names=None):
    """Write the redrawn sheets (gfx/out) into every copy on the unpacked disc. A packed sheet gets the room of the
    original stream and the zeros behind it, up to the end of its sector."""
    for texture in textures(files):
        if names is not None and texture.name not in names:
            continue
        data = bytearray(raw(files, texture))
        pixels = Image.open(OUT / f"{texture.name}.png").tobytes()
        if texture.bpp == 4:
            pixels = bytes(a | b << 4 for a, b in zip(pixels[::2], pixels[1::2]))
        data[:len(pixels)] = pixels
        payload = lzss.compress(bytes(data)) if texture.packed else bytes(data)
        for file, offset in texture.places:
            end = offset + (lzss.decompress(files[file], offset)[1] if texture.packed else len(data))
            limit = end
            while file == disc.CDIMG and limit % disc.DATA and not files[file][limit]:
                limit += 1
            if len(payload) > limit - offset:
                raise ValueError(f"{texture.name}: {len(payload)} bytes, room for {limit - offset}")
            files[file][offset:max(end, offset + len(payload))] = payload.ljust(end - offset, b"\0")


def view(name, x, y, w, h, zoom, out, folder):
    """Enlarged part of a sheet with a line every 8 px, for reading boxes off it."""
    image = Image.open(folder / f"{name}.png").convert("RGB").crop((x, y, x + w, y + h))
    sheet = Image.new("RGB", (w * zoom + 24, h * zoom + 14), (40, 0, 60))
    sheet.paste(image.resize((w * zoom, h * zoom), 0), (24, 14))
    pen = ImageDraw.Draw(sheet)
    for i in range(0, w + 1, 8):
        pen.line([(24 + i * zoom, 14), (24 + i * zoom, 14 + h * zoom)], fill=(0, 90, 200) if i % 16 else (200, 60, 0))
        if i % 16 == 0:
            pen.text((25 + i * zoom, 1), str(x + i), fill=(255, 255, 0))
    for i in range(0, h + 1, 8):
        pen.line([(24, 14 + i * zoom), (24 + w * zoom, 14 + i * zoom)], fill=(0, 90, 200) if (y + i) % 16 else (200, 60, 0))
        pen.text((1, 14 + i * zoom), str(y + i), fill=(255, 255, 0))
    sheet.save(out)


def main(argv):
    if argv[:1] == ["view"] and len(argv) >= 8:
        view(argv[1], *(int(v) for v in argv[2:7]), argv[7], OUT if "--en" in argv else JP)
        return 0
    if argv[:1] == ["pixels"] and len(argv) == 6:  # palette indices of a box
        x, y, w, h = (int(v) for v in argv[2:])
        px = Image.open(JP / f"{argv[1]}.png").load()
        for j in range(y, y + h):
            print(j, " ".join(f"{px[i, j]:x}" for i in range(x, x + w)))
        return 0
    if argv[:1] == ["render"]:
        names = argv[1:] or [p.stem for p in sorted(ROWS.glob("*.tsv"))]
        failed = 0
        for name in names:
            bad = render(name)
            failed += bool(bad)
            print(name, *(bad or ["OK"]), sep="\n  " if bad else " ")
        if not argv[1:]:  # the whole survey: every lettered sheet needs its rows
            for missing in sorted({p.stem for p in JP.glob("*.png")} - set(names)):
                print(f"{missing}: no gfx/{missing}.tsv")
                failed += 1
        return 1 if failed else 0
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
