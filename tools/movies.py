"""English subtitles in the movies: tbl/movies.tsv replaces the Japanese text burned into the black bar (docs/re/movies.md).

    python -X utf8 tools/movies.py OUT.bin       write the changed movie sectors into a copy of the original disc
    python -X utf8 tools/movies.py --strs DIR    the changed movies as raw 2352-byte .str files, for ffmpeg (-f psxstr)

STR version 2 stores every macroblock on its own (the DC level is absolute), so only the 16x16 blocks that hold text are
encoded again. All other blocks keep their exact bits, and each column is padded back to its old 16-bit phase, so the
picture is not touched and the patch does not carry it. The one change to the picture: the small エアーズ across the moving
logo is painted out with gfx/movies/logo_<movie>.png (LOGO)."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import math
import re
import struct
import sys

import numpy as np

import disc
import pixelfont
from check_rom import ROOT

ROM = ROOT / "rom" / "Airs, The (Japan).bin"
TABLE = ROOT / "tbl" / "movies.tsv"
# movie: (sectors, first sector of every copy). ALLMOV.STR (sector 23) is s1 s3 s4 s6_1 s6_2 s6_2 end to end.
MOVIES = {"s1": (20403, (136789, 23)), "s3": (4684, (157192, 20426)), "s4": (4368, (161876, 25110)),
          "s6_1": (30474, (166244, 29478, 278673)),  # 278673 is S777.STR
          "s6_2": (22785, (196718, 59952, 82737)), "loop": (15697, (249206,))}
COLUMNS, ROWS = 20, 15
CLEAR = 184  # first pixel row that is text only; blasts in the picture bleed down to about row 182
TOP = {"1": 187, "2": 202}
CHUNK = 2016
END = "0111111111"
# movie: (first frame, last, box x, y, w, h). The sheet holds that box of every frame, LOGO_COLUMNS in a row; alpha marks
# the pixels to replace, in whole 2x2 cells (one colour sample).
LOGO = {"s1": (759, 866, 46, 82, 228, 58), "loop": (297, 401, 0, 80, 154, 90)}
LOGO_COLUMNS = 6
LOGO_SHEETS = ROOT / "gfx" / "movies"

# MPEG-1 AC codes in (run, level) order: levels 1.. of run 0, then of run 1, ... as code/length.
_LEVELS = [40, 18, 5, 4, 3, 3, 3] + [2] * 10 + [1] * 15
_CODES = """3/2 4/4 5/5 6/7 26/8 21/8 a/10 1d/12 18/12 13/12 10/12 1a/13 19/13 18/13 17/13 1f/14 1e/14 1d/14 1c/14 1b/14 1a/14
19/14 18/14 17/14 16/14 15/14 14/14 13/14 12/14 11/14 10/14 18/15 17/15 16/15 15/15 14/15 13/15 12/15 11/15 10/15
3/3 6/6 25/8 c/10 1b/12 16/13 15/13 1f/15 1e/15 1d/15 1c/15 1b/15 1a/15 19/15 13/16 12/16 11/16 10/16
5/4 4/7 b/10 14/12 14/13 7/5 24/8 1c/12 13/13 6/5 f/10 12/12 7/6 9/10 12/13 5/6 1e/12 14/16 4/6 15/12 7/7 11/12 5/7 11/13
27/8 10/13 23/8 1a/16 22/8 19/16 20/8 18/16 e/10 17/16 d/10 16/16 8/10 15/16
1f/12 1a/12 19/12 17/12 16/12 1f/13 1e/13 1d/13 1c/13 1b/13 1f/16 1e/16 1d/16 1c/16 1b/16""".split()
VLC = dict(zip(((run, level) for run, top in enumerate(_LEVELS) for level in range(1, top + 1)),
               (format(int(c, 16), f"0{n}b") for c, n in (code.split("/") for code in _CODES))))
PLAIN = {code: key for key, code in VLC.items()}
ESCAPE = "000001"


def _trie(codes):
    """The codes as one regex without backtracking."""
    if codes == [""]:
        return ""
    parts = [bit + _trie([c[1:] for c in codes if c[0] == bit]) for bit in "01" if any(c[0] == bit for c in codes)]
    return parts[0] if len(parts) == 1 else f"(?:{'|'.join(parts)})"


CODE = re.compile(f"({_trie(list(VLC.values()))})([01])|{ESCAPE}([01]{{6}})([01]{{10}})")
_ANY = CODE.pattern.replace("(?:", "\0").replace("(", "(?:").replace("\0", "(?:")
BLOCK = re.compile(f"([01]{{10}})((?:{_ANY})*+)10")
MACROBLOCK = re.compile(f"(?:[01]{{10}}(?:{_ANY})*+10){{6}}")

QUANT = np.array([2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38,
                  22, 22, 26, 27, 29, 34, 37, 40, 22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58,
                  26, 27, 29, 34, 38, 46, 56, 69, 27, 29, 35, 38, 46, 56, 69, 83], float)
ZIGZAG = sorted(range(64), key=lambda i: (i // 8 + i % 8, i // 8 if (i // 8 + i % 8) % 2 else i % 8))
DCT = np.array([[math.sqrt((1 if u == 0 else 2) / 8) * math.cos((2 * x + 1) * u * math.pi / 16) for x in range(8)]
                for u in range(8)])


def signed(bits):
    value = int(bits, 2)
    return value - 1024 if value & 512 else value


@lru_cache(4096)
def decode(bits, q):
    """One macroblock as (6, 8, 8) pixels: Cr, Cb, then the four Y blocks. Shared: copy before writing."""
    out = []
    for m in BLOCK.finditer(bits):
        coef, at = np.zeros(64), 0
        coef[0] = signed(m[1]) * 2
        for c in CODE.finditer(m[2]):
            run, level = PLAIN[c[1]] if c[1] else (int(c[3], 2), signed(c[4]))
            at += run + 1
            i = ZIGZAG[at]
            coef[i] = (-level if c[1] and c[2] == "1" else level) * QUANT[i] * q / 8
        out.append(DCT.T @ coef.reshape(8, 8) @ DCT + 128)
    return np.clip(np.array(out), 0, 255)


@lru_cache(4096)
def encode(pixels, q, floor):
    """The macroblock (the bytes of its float array) as codes. floor: AC levels smaller than this are dropped."""
    codes = []
    for block in np.frombuffer(pixels).reshape(6, 8, 8):
        coef = (DCT @ (block - 128) @ DCT.T).ravel()
        level = np.rint(coef * 8 / (QUANT * q)).astype(int)
        level[np.abs(level) < floor] = 0
        level = np.clip(level, -511, 511)
        codes.append(format(int(np.clip(round(coef[0] / 2), -512, 510)) & 1023, "010b"))
        at, level = 0, level[ZIGZAG].tolist()
        for i in range(1, 64):
            if level[i]:
                code = VLC.get((i - at - 1, abs(level[i])))
                codes.append(code + "01"[level[i] < 0] if code
                             else ESCAPE + format(i - at - 1, "06b") + format(level[i] & 1023, "010b"))
                at = i
        codes.append("10")
    return tuple(codes)


def thin(bits, spare):
    """The same macroblocks at least spare bits shorter: the finest detail of the busiest blocks goes first."""
    blocks = [[m[1], *(c[0] for c in CODE.finditer(m[2]))] for m in BLOCK.finditer(bits)]
    while spare > 0:
        most = max(map(len, blocks))
        for block in blocks:
            if spare > 0 and len(block) == most > 1:
                spare -= len(block.pop())
    return "".join("".join(block) + "10" for block in blocks)


def align(codes, phase):
    """Lengthen the codes, same pixels, until their size is phase modulo 16. Unchanged if there is nothing to stretch."""
    size = sum(map(len, codes))
    if (size - phase) % 2:
        for i, code in enumerate(codes):
            if len(code) % 2 and len(code) < 18:  # one odd code as an escape turns the parity
                run, level = PLAIN[code[:-1]]
                codes[i] = ESCAPE + format(run, "06b") + format((-level if code[-1] == "1" else level) & 1023, "010b")
                size += 22 - len(code)
                break
        else:
            return codes
    zero = [i for i, code in enumerate(codes) if code == "10" and len(codes[i - 1]) == 10]  # ends of empty blocks
    if zero:
        codes[zero[0]] = (ESCAPE + "0" * 16) * next(n for n in range(8) if (size + 22 * n - phase) % 16 == 0) + "10"
    return codes


def to_bits(data):
    return format(int.from_bytes(np.frombuffer(data, "<u2").astype(">u2").tobytes(), "big"), f"0{len(data) * 8}b")


def to_bytes(bits):
    bits += "0" * (-len(bits) % 32)
    return np.frombuffer(int(bits, 2).to_bytes(len(bits) // 8, "big"), ">u2").astype("<u2").tobytes()


def split(bits):
    """Start of every macroblock, plus the end of the last."""
    marks = [0]
    for _ in range(COLUMNS * ROWS):
        marks.append(MACROBLOCK.match(bits, marks[-1]).end())
    if bits[marks[-1]:marks[-1] + 10] != END:
        raise ValueError("no end mark after the last macroblock")
    return marks


def words(bits):
    """Header word 0: the decoder's output size in 32-bit words, counted in steps of 32."""
    count = sum(2 + sum(1 for _ in CODE.finditer(m[2])) for m in BLOCK.finditer(bits))
    return -(-count // 64) * 32


def draw(text, x, y, light, canvas):
    for px, py in pixelfont.pixels(text, "tall", track=2):
        canvas[y + py, x + px] = max(canvas[y + py, x + px], light)


def fit(text, light, box, canvas):
    """The falling scream: the text scaled to the height of the Japanese one, on the same centre."""
    from PIL import Image
    x0, y0, x1, y1 = box
    ink = pixelfont.pixels(text, "tall", bold=True)
    small = np.zeros((11, pixelfont.width(text, bold=True)), np.uint8)
    for px, py in ink:
        small[py, px] = 255
    high = y1 - y0 + 1
    wide = max(1, round(small.shape[1] * high / 11))
    big = np.asarray(Image.fromarray(small).resize((wide, high), Image.LANCZOS)) / 255 * light
    left = min(max(0, (x0 + x1 - wide) // 2), 320 - wide)
    canvas[y0:y0 + high, left:left + wide] = big


def cues():
    """{movie: [(first, full, last, gone, line, x, English)]}"""
    out = {}
    for row in TABLE.read_text(encoding="utf-8").splitlines()[1:]:
        movie, first, full, last, gone, line, x, _, en = row.split("\t")
        out.setdefault(movie, []).append((int(first), int(full), int(last), int(gone), line, x, en))
    return out


def layout(rows):
    """Rows with x as a number: `c` centres, `+` follows the row above on the same line."""
    out, end, before = [], 0, ""
    for first, full, last, gone, line, x, en in rows:
        wide = pixelfont.width(en, track=2)
        at = 0 if x == "fit" else (320 - wide) // 2 if x == "c" else int(x) if x != "+" else (
            end + (2 if en.startswith(".") and before[-1].isalnum() else pixelfont.SPACE + 3))
        end, before = at + wide, en
        if at < 8 and x != "fit" or end > 312:
            raise ValueError(f"does not fit the screen ({at}-{end}): {en}")
        line = "fit" if x == "fit" else line
        for other, stop, text in ((r, r[5] + pixelfont.width(r[6], track=2), r[6]) for r in out):
            if (first <= other[3] and other[0] <= gone  # both on screen, in the same row (the scream can be anywhere)
                    and ("fit" in (line, other[4]) or line == other[4] and at < stop + 2 and other[5] < end + 2)):
                raise ValueError(f"drawn over each other in frames {max(first, other[0])}-{min(gone, other[3])}: {text} / {en}")
        out.append((first, full, last, gone, line, at, en))
    return out


@lru_cache(None)
def logo_sheet(movie):
    from PIL import Image
    return np.asarray(Image.open(LOGO_SHEETS / f"logo_{movie}.png").convert("RGBA")).astype(float)


def logo(movie, number):
    """{(column, row): (mask, Y, Cr, Cb)} of the macroblocks whose katakana is painted out in this frame."""
    first, last, x, y, w, h = LOGO.get(movie, (0, -1, 0, 0, 0, 0))
    if not first <= number <= last:
        return {}
    down, across = divmod(number - first, LOGO_COLUMNS)
    screen = np.zeros((ROWS * 16, COLUMNS * 16, 4))
    screen[y:y + h, x:x + w] = logo_sheet(movie)[down * h:down * h + h, across * w:across * w + w]
    r, g, b = (screen[..., i] for i in range(3))
    light = 0.299 * r + 0.587 * g + 0.114 * b
    red, blue = (r - light) / 1.402 + 128, (b - light) / 1.772 + 128
    out = {}
    for col in range(COLUMNS):
        for row in range(ROWS):
            part = np.s_[row * 16:row * 16 + 16, col * 16:col * 16 + 16]
            if (mask := screen[part][..., 3] > 0).any():
                small = [v[part].reshape(8, 2, 8, 2).mean((1, 3)) for v in (red, blue)]
                out[col, row] = mask, light[part], *small
    return out


def frame(data, chunks, number, rows, movie=None):
    """The frame's bitstream with its subtitles in English and its logo clean, or None when it has neither."""
    active = [r for r in rows if r[0] <= number <= r[3]]
    paint = logo(movie, number)
    if not active and not paint:
        return None
    q = struct.unpack("<H", data[4:6])[0]
    bits = to_bits(data[8:])
    marks = split(bits)
    source = {}
    for col in range(COLUMNS):
        for row in range(min([CLEAR // 16, *(r for _, r in paint)]), ROWS):
            n = col * ROWS + row
            source[col, row] = decode(bits[marks[n]:marks[n + 1]], q)
    plane = np.zeros((ROWS * 16, COLUMNS * 16))
    for (col, row), mb in source.items():
        plane[row * 16:row * 16 + 16, col * 16:col * 16 + 16] = np.block([[mb[2], mb[3]], [mb[4], mb[5]]])
    canvas = plane.copy()
    if active:
        canvas[CLEAR:] = 0
    for (col, row), (mask, light, _, _) in paint.items():
        canvas[row * 16:row * 16 + 16, col * 16:col * 16 + 16][mask] = light[mask]
    for first, full, last, gone, line, x, en in active:
        light = 255 * min(1, (number - first + 1) / (full - first + 1), (gone - number + 1) / (gone - last + 1))
        if line == "fit":
            ys, xs = np.where(plane[CLEAR - 4:] > max(24, plane[CLEAR:].max() * 0.4))
            canvas[CLEAR - 4:] = 0
            if len(ys):
                fit(en, plane[CLEAR:].max(), (xs.min(), ys.min() + CLEAR - 4, xs.max(), ys.max() + CLEAR - 4), canvas)
        else:
            draw(en, x, TOP[line], light, canvas)
    change = np.abs(canvas - plane).reshape(ROWS, 16, COLUMNS, 16).max((1, 3))
    dirty = {(col, row) for col, row in source if change[row, col] > 6 or (col, row) in paint}
    for floor, pad in ((1, True), (1, False), (2, False), (4, False)):
        out, size = [], 0
        for col in range(COLUMNS):
            base = col * ROWS
            hit = [r for r in range(ROWS) if (col, r) in dirty]
            if not hit:
                part = [bits[marks[base]:marks[base + ROWS]]]
            else:
                codes = []
                for row in range(hit[0], hit[-1] + 1):
                    mb = source[col, row].copy()
                    if row in hit:
                        y = canvas[row * 16:row * 16 + 16, col * 16:col * 16 + 16]
                        mb[2:] = y[:8, :8], y[:8, 8:], y[8:, :8], y[8:, 8:]
                        if active:
                            mb[:2, max(0, CLEAR - row * 16) // 2:] = 128  # above that: colour of the picture's glow
                        if (col, row) in paint:
                            mask, _, red, blue = paint[col, row]
                            mb[0][mask[::2, ::2]], mb[1][mask[::2, ::2]] = red[mask[::2, ::2]], blue[mask[::2, ::2]]
                    codes += encode(mb.tobytes(), q, floor)
                head, stop = bits[marks[base]:marks[base + hit[0]]], marks[base + hit[-1] + 1]
                if pad:
                    codes = align(codes, (stop - size - len(head)) % 16)
                part = [head, *codes, bits[stop:marks[base + ROWS]]]
            size += sum(map(len, part))
            out += part
        body = "".join(out)
        over = 64 + len(body) + 10 - chunks * CHUNK * 8
        if over <= 0:
            break
    if over > 0:
        body = thin(body, over)
    split(body + END)
    return struct.pack("<H", words(body)) + data[2:8] + to_bytes(body + END)


def work(job):
    """(movie, [(copy, sector in the movie, raw sector)]) for one run of frames."""
    movie, rows, frames = job
    out = []
    with ROM.open("rb") as f:
        for number, sectors in frames:
            raw = []
            for s in sectors:
                f.seek((MOVIES[movie][1][0] + s) * disc.RAW + 24)
                raw.append(f.read(disc.DATA))
            size = struct.unpack("<I", raw[0][12:16])[0]
            old = b"".join(r[32:] for r in raw)[:size]
            new = frame(old, len(raw), number, rows, movie)
            if new is None:
                continue
            filled = new.ljust(CHUNK * len(raw), b"\0")
            for i, (s, r) in enumerate(zip(sectors, raw)):
                head = r[:12] + struct.pack("<I", len(new)) + r[16:20] + new[:2] + r[22:32]
                out.append((s, head + filled[i * CHUNK:i * CHUNK + CHUNK]))
    places = [(copy, s) for copy in range(len(MOVIES[movie][1])) for s, _ in out]
    heads = []
    with ROM.open("rb") as f:
        for copy, s in places:
            f.seek((MOVIES[movie][1][copy] + s) * disc.RAW)
            heads.append(f.read(24))
    raws = disc.form1_many(heads, [payload for _, payload in out] * len(MOVIES[movie][1]))
    return movie, [(copy, s, raw) for (copy, s), raw in zip(places, raws)]


def jobs():
    """Runs of 40 frames that hold subtitles or the logo. Frames count from 0, as ffmpeg numbers them."""
    out = []
    with ROM.open("rb") as f:
        for movie, rows in cues().items():
            rows, frames = layout(rows), {}
            count, copies = MOVIES[movie]
            f.seek(copies[0] * disc.RAW)
            data = f.read(count * disc.RAW)
            for s in range(count):
                head = data[s * disc.RAW + 24:s * disc.RAW + 56]
                if head[:4] == b"\x60\x01\x01\x80":
                    frames.setdefault(struct.unpack("<I", head[8:12])[0] - 1, []).append(s)
            first, last = LOGO.get(movie, (0, -1))[:2]
            due = [(n, s) for n, s in sorted(frames.items()) if first <= n <= last or any(r[0] <= n <= r[3] for r in rows)]
            out += [(movie, rows, due[i:i + 40]) for i in range(0, len(due), 40)]
    return out


def install(image):
    """Write every changed sector into image, a full copy of the original disc."""
    done = 0
    with image.open("r+b") as f, ProcessPoolExecutor(8) as pool:
        for movie, raws in pool.map(work, jobs()):
            for copy, s, raw in raws:
                f.seek((MOVIES[movie][1][copy] + s) * disc.RAW)
                f.write(raw)
                done += 1
    return done


def main(argv):
    if len(argv) == 2 and argv[0] == "--strs":
        folder = ROOT / argv[1]
        folder.mkdir(parents=True, exist_ok=True)
        files = {}
        with ROM.open("rb") as f:
            for movie in cues():
                f.seek(MOVIES[movie][1][0] * disc.RAW)
                files[movie] = bytearray(f.read(MOVIES[movie][0] * disc.RAW))
        with ProcessPoolExecutor(8) as pool:
            for movie, raws in pool.map(work, jobs()):
                for copy, s, raw in raws:
                    if copy == 0:
                        files[movie][s * disc.RAW:(s + 1) * disc.RAW] = raw
        for movie, data in files.items():
            (folder / f"{movie}.str").write_bytes(data)
        print("wrote", *files)
        return 0
    if len(argv) != 1 or argv[0].startswith("-"):
        sys.exit(__doc__)
    print("movie sectors written:", install(ROOT / argv[0]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
