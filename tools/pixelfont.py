"""Narrow proportional pixel font drawn for this project (MIT, docs/fonts.md): redrawn labels and menu name strips.

Each glyph is 9 design rows (7 of capital height, 2 below the line), one hex digit pair per row, bit 7 = left column.
ª is a narrower a, for two letters in one 8 px cell. Three sizes come from the same rows: "small" 7+2 px, "normal" 9+2 px and "tall" 11+3 px, by repeating rows whose shape is a stem."""

# char: ink width, rows top to bottom (hex, left column = highest bit of the ink width)
_SOURCE = """
A 4 6 9 9 F 9 9 9 0 0
B 4 E 9 9 E 9 9 E 0 0
C 4 6 9 8 8 8 9 6 0 0
D 4 E 9 9 9 9 9 E 0 0
E 4 F 8 8 E 8 8 F 0 0
F 4 F 8 8 E 8 8 8 0 0
G 4 6 9 8 B 9 9 7 0 0
H 4 9 9 9 F 9 9 9 0 0
I 1 1 1 1 1 1 1 1 0 0
J 4 1 1 1 1 1 9 6 0 0
K 4 9 9 A C A 9 9 0 0
L 4 8 8 8 8 8 8 F 0 0
M 5 11 1B 15 15 11 11 11 0 0
N 4 9 D D B B 9 9 0 0
O 4 6 9 9 9 9 9 6 0 0
P 4 E 9 9 E 8 8 8 0 0
Q 4 6 9 9 9 9 A 5 0 0
R 4 E 9 9 E A 9 9 0 0
S 4 7 8 8 6 1 1 E 0 0
T 3 7 2 2 2 2 2 2 0 0
U 4 9 9 9 9 9 9 6 0 0
V 4 9 9 9 9 9 6 6 0 0
W 5 11 11 11 15 15 15 A 0 0
X 4 9 9 9 6 9 9 9 0 0
Y 3 5 5 5 2 2 2 2 0 0
Z 4 F 1 2 4 8 8 F 0 0
a 4 0 0 6 1 7 9 7 0 0
ª 3 0 0 6 1 7 5 7 0 0
b 4 8 8 E 9 9 9 E 0 0
c 4 0 0 6 9 8 9 6 0 0
d 4 1 1 7 9 9 9 7 0 0
e 4 0 0 6 9 F 8 7 0 0
f 3 1 2 7 2 2 2 2 0 0
g 4 0 0 7 9 9 9 7 1 6
h 4 8 8 E 9 9 9 9 0 0
i 1 1 0 1 1 1 1 1 0 0
j 2 1 0 1 1 1 1 1 1 2
k 4 8 8 9 A C A 9 0 0
l 1 1 1 1 1 1 1 1 0 0
m 5 0 0 1A 15 15 15 15 0 0
n 4 0 0 E 9 9 9 9 0 0
o 4 0 0 6 9 9 9 6 0 0
p 4 0 0 E 9 9 9 E 8 8
q 4 0 0 7 9 9 9 7 1 1
r 3 0 0 5 6 4 4 4 0 0
s 4 0 0 7 8 6 1 E 0 0
t 3 2 2 7 2 2 2 1 0 0
u 4 0 0 9 9 9 9 7 0 0
v 4 0 0 9 9 9 6 6 0 0
w 5 0 0 11 15 15 15 A 0 0
x 4 0 0 9 9 6 9 9 0 0
y 4 0 0 9 9 9 9 7 1 6
z 4 0 0 F 1 6 8 F 0 0
0 4 6 9 9 9 9 9 6 0 0
1 3 2 6 2 2 2 2 7 0 0
2 4 6 9 1 2 4 8 F 0 0
3 4 6 9 1 6 1 9 6 0 0
4 4 1 3 5 9 F 1 1 0 0
5 4 F 8 E 1 1 9 6 0 0
6 4 6 8 8 E 9 9 6 0 0
7 4 F 1 1 2 2 4 4 0 0
8 4 6 9 9 6 9 9 6 0 0
9 4 6 9 9 7 1 1 6 0 0
! 1 1 1 1 1 1 0 1 0 0
? 4 6 9 1 2 2 0 2 0 0
. 1 0 0 0 0 0 0 1 0 0
, 1 0 0 0 0 0 0 1 1 0
: 1 0 0 1 0 0 0 1 0 0
; 1 0 0 1 0 0 0 1 1 0
' 1 1 1 0 0 0 0 0 0 0
" 3 5 5 0 0 0 0 0 0 0
( 2 1 2 2 2 2 2 1 0 0
) 2 2 1 1 1 1 1 2 0 0
[ 2 3 2 2 2 2 2 3 0 0
] 2 3 1 1 1 1 1 3 0 0
- 3 0 0 0 7 0 0 0 0 0
+ 3 0 0 2 7 2 0 0 0 0
/ 3 1 1 2 2 2 4 4 0 0
& 4 4 A A 4 B A 5 0 0
% 4 9 9 2 2 4 9 9 0 0
* 3 0 5 2 5 0 0 0 0 0
= 4 0 0 F 0 F 0 0 0 0
< 3 0 1 2 4 2 1 0 0 0
> 3 0 4 2 1 2 4 0 0 0
~ 4 0 0 5 A 0 0 0 0 0
_ 4 0 0 0 0 0 0 0 F 0
# 5 A A 1F A 1F A A 0 0
"""
SPACE = 2
# Which design rows each size draws. Repeats fall on stems, so bowls keep their shape.
SIZES = {"small": (0, 1, 2, 3, 4, 5, 6, 7, 8), "normal": (0, 1, 1, 2, 3, 4, 5, 5, 6, 7, 8),
         "tall": (0, 1, 1, 1, 2, 3, 3, 4, 5, 5, 6, 7, 7, 8)}
CAPS = {"small": 7, "normal": 9, "tall": 11}  # rows above the line


def _load():
    glyphs = {}
    for line in _SOURCE.strip().splitlines():
        char, width, *rows = line.split(" ")
        width, rows = int(width), [int(r, 16) for r in rows]
        if len(rows) != 9 or max(rows) >> width:
            raise ValueError(f"bad glyph {line!r}")
        glyphs[char] = width, rows
    return glyphs


GLYPHS = _load()


def width(text, bold=False, track=1):
    """Ink width of a line."""
    total = 0
    for char in text:
        total += SPACE + 1 if char == " " else GLYPHS[char][0] + bold + track
    return max(total - track, 0)


def pixels(text, size="normal", bold=False, track=1):
    """[(x, y)] of the ink, from the top of the capitals. bold doubles each stroke to the right."""
    at, out = 0, set()
    for char in text:
        if char == " ":
            at += SPACE + 1
            continue
        ink, rows = GLYPHS[char]
        for y, n in enumerate(SIZES[size]):
            for x in range(ink):
                if rows[n] >> (ink - 1 - x) & 1:
                    out.add((at + x, y))
                    if bold:
                        out.add((at + x + 1, y))
        at += ink + bold + track
    return sorted(out)
