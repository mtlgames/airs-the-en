"""Lay the English of a dialogue script out in the 16-cell, 4-row box and return the script's new instructions.

One cell holds two ASCII letters (tools/asm/pairs.asm) or one full-width character or name letter. The engine
moves to the next row by itself after the 16th cell. Text that needs more than four rows gets extra pages with the
same wait-and-clear instruction the original uses, and the speaker's idle/talk expression around it."""
import re
import unicodedata

import form
import latin
import markers

COLS = 32
ROWS = 4
ARROW = 2       # columns the page cursor needs at the end of the last row
NAME = 12       # six name cells
HAND = 2        # the choice cursor
JAPANESE = re.compile(r"[\u3041-\u3096\u30a1-\u30fa\u3400-\u9fff\u3005]")
MARKS = str.maketrans({"・": ".", "…": "...", "。": ".", "、": ",", "「": '"', "」": '"', "『": "'", "』": "'", "ー": "-",
                       "─": "-", "―": "-", "〜": "~", "～": "~", "’": "'", "‘": "'", "“": '"', "”": '"', "　": " "})


class Overflow(ValueError):
    pass


def auto(core):
    """English for a line of only punctuation and names (！！, {hero}・・・), else None."""
    if any(JAPANESE.match(c) or c.isalnum() for c in form.TOKEN.sub("", core)):
        return None
    text = "".join(i if i.startswith(("[", "{")) else i.translate(MARKS) for i in form.items(core))
    return "".join(i if len(i) > 1 or i in "♥♪" else unicodedata.normalize("NFKC", i) for i in form.items(text)).strip()


class Writer:
    """Pairs letters into cells. A cell has one colour, so a space or mark takes the colour of its neighbour."""

    def __init__(self):
        self.out = []       # control tokens and ASCII runs of even length
        self.col = self.row = 0
        self.colour = form.PLAIN
        self.half = None    # (character, colour) waiting for its neighbour
        self.held = []      # codes that arrived in the middle of a cell
        self.skip = False   # a space already drawn as padding
        self.variable = False  # current row holds a runtime-printed value (cmd:15, cmd:08)
        self.talk = ""

    def _emit(self, text, colour):
        if colour != self.colour:
            self.out.append(f"[color:{colour}]")
            self.colour = colour
        self.out.append(text)
        self.col += 2
        self.out += self.held
        self.held = []

    def flush(self):
        if self.half:
            char, colour = self.half
            self.half = None
            self._emit(char + " ", colour)
            return True
        return False

    def char(self, char, colour):
        if self.skip:
            self.skip = False
            if char == " ":
                return
        if ord(char) > 126:
            self.flush()
            self._emit(char, colour)
        elif self.half:
            first, other = self.half
            self.half = None
            if colour != other and (first == " " or not first.isalnum() and char.isalnum()):
                other = colour
            self._emit(first + char, other)
        else:
            self.half = char, colour

    def name(self, token, colour):
        self.flush()
        letters = form.NAMES[token]
        start = self.col
        for letter in letters:
            self._emit(f"[name:{letter}]", colour)
        self.col = start + NAME
        self.skip = False

    def code(self, token):
        if token.startswith("[voice:"):
            self.talk = token
        if token == "[wait]" and self.half:
            self.skip = self.flush()
        if self.half:
            self.held.append(token)
        else:
            self.out.append(token)

    def blank(self):
        self.flush()
        self.out.append("　")
        self.col += 2

    def newline(self):
        self.flush()
        self.skip = False
        if self.col < COLS or self.variable:
            self.out.append("[n]")
            self.colour = form.PLAIN
        self.row += 1
        self.col = 0
        self.variable = False

    def reserve(self, width):
        """Reserve up to `width` columns for a runtime-printed value (cmd:15 number, cmd:08 info title)."""
        self.flush()
        self.col = min(self.col + width, COLS)
        self.variable = True

    def page(self, idle):
        talk = self.talk
        self.flush()
        if idle and talk and idle != talk:
            self.out.append(idle)
        self.out.append("[page]")
        if idle and talk and idle != talk:
            self.out.append(talk)
        self.clear()

    def clear(self):
        """The page and cmd:90 handlers (8001A834, 8001C984) also go back to white."""
        self.row = self.col = 0
        self.colour = form.PLAIN
        self.skip = False
        self.variable = False

    @property
    def used(self):
        return self.col + bool(self.half)


def words(text, colour):
    """[[(kind, value, colour)...]] split at spaces, with None for a hard line break."""
    result, word = [], []
    for item in form.items(text):
        if item in (" ", "[n]"):
            if word:
                result.append(word)
                word = []
            if item == "[n]":
                result.append(None)
            elif result and result[-1] is None or not result:
                result.append([("indent", " ", colour)])
        elif item.startswith("[color:"):
            colour = int(item[7])
        elif item in form.NAMES:
            word.append(("name", item, colour))
        elif item.startswith("[name:"):
            word.append(("cell", item, colour))
        elif item.startswith("["):
            word.append(("code", item, colour))
        else:
            word.append(("char", item, colour))
    return result + ([word] if word else [])


def advance(word, col):
    """The column after drawing word at col."""
    for kind, value, _ in word:
        if kind == "name":
            col += col % 2 + NAME
        elif kind == "cell" or kind == "char" and ord(value) > 126:
            col += col % 2 + 2
        elif kind in ("char", "indent"):
            col += 1
        elif value == "[wait]":  # Writer.code pads the cell
            col += col % 2
    return col


def bare(word):
    return all(kind == "indent" for kind, *_ in word)


def rows(text, col, row, last=ROWS - 1, variable=False):
    """Greedy rows for one page from (col, row): ([[word..]..], words used)."""
    lines, line = [], []
    named = False
    at = 0
    glued = True  # no space before a row's first word or after an indent
    for n, word in enumerate(text):
        if word is None:
            lines.append(line)
            line, col, row, named, glued, variable = [], 0, row + 1, False, True, False
            at = n + 1
            if row > last:
                return lines, at
            continue
        has_name = any(kind in ("name", "cell") for kind, *_ in word)
        start = col if glued else col + 1
        end = advance(word, start)
        limit = COLS - ARROW if row == last or named or has_name or variable else COLS
        if end > limit and (line or col):
            lines.append(line)
            line, col, row, named, variable = [], 0, row + 1, False, False
            if row > last:
                return lines, at
            start = 0
            end = advance(word, 0)
            limit = COLS - ARROW if row == last or has_name else COLS
        if end > limit:
            raise Overflow(f"word too long: {''.join(v for _, v, _ in word)!r}")
        line.append(word)
        named |= has_name
        col, glued = end, bare(word)
        at = n + 1
    return lines + [line], at


def spoken(word):
    return "".join(value for kind, value, _ in word or () if kind == "char")


def cut(text, end):
    """A page break at a sentence end when that leaves a reasonably full page, else where the rows ran out."""
    full = sum(len(spoken(w)) + 1 for w in text[:end])
    size, best = 0, None
    left = sum(len(spoken(w)) + 1 for w in text[end:])
    for n, word in enumerate(text[:end], 1):
        size += len(spoken(word)) + 1
        said = spoken(word).rstrip("\"')")
        if said.endswith((".", "!", "?", "~", "♥", "♪")) and size >= full * 0.25:
            best = n
        elif left < 16 and said.endswith((",", ";", ":", "-")) and size >= full * 0.4 and best is None:
            best = n
    if best is None and left < 12 and end > 6:
        best = end - 3
    return best or end


def draw(writer, lines):
    for n, line in enumerate(lines):
        if n:
            writer.newline()
        glued = True
        for word in line:
            if not glued and writer.used:
                writer.char(" ", word[0][2])
            glued = bare(word)
            for kind, value, colour in word:
                if kind == "name":
                    writer.name(value, colour)
                elif kind == "cell":
                    writer.flush()
                    writer._emit(value, colour)
                elif kind == "code":
                    writer.code(value)
                else:
                    writer.char(value, colour)


def staging(writer, text, breaks):
    """Codes around the words. A blank only matters as a typing delay after a speed code."""
    timed = False
    for item in form.items(text):
        if item == "　":
            if timed and writer.used + 2 <= COLS - ARROW:
                writer.blank()
            timed = False
        elif item == "[n]":
            if breaks:
                writer.newline()
        else:
            writer.code(item)
            timed = item.startswith("[speed:")


def core_text(entry):
    """(core, base colour) in translator form."""
    if entry["box"] == "choice":
        return form.choice(entry["jp"])[1], form.PLAIN
    p = form.parts(entry["jp"])
    return p.core, p.colour


def entry(writer, row, english, names, paged=True, followed=False):
    """Draw one entry. english is its core. followed: more text comes before the box is cleared."""
    if row["box"] == "choice":
        first, core = form.choice(row["jp"])
        lines = english.split("[n]")
        if len(lines) != core.count("[n]") + 1:
            raise Overflow(f"choice has {len(lines)} lines, needs {core.count('[n]') + 1}")
        for _ in range(first - writer.row):
            writer.newline()
        for n, line in enumerate(lines):
            if n:
                writer.newline()
            text = words("  " + line, form.PLAIN)
            end = 0
            for word in text:
                end = advance(word, end + (end > HAND))
            if end > COLS - ARROW:
                raise Overflow(f"choice line is {end - HAND} columns, limit {COLS - ARROW - HAND}: {line!r}")
            draw(writer, [text])
        writer.flush()
        return
    p = form.parts(row["jp"])
    staging(writer, p.prefix, False)
    if p.header:
        label = names[p.header]
        draw(writer, [words(label, 6)])
        writer.newline()
    if not p.core:
        staging(writer, p.lead + p.tail, followed)
        writer.flush()
        return
    staging(writer, p.lead, False)
    text = words(english, p.colour)
    idle = next((t for t in reversed(form.TOKEN.findall(p.tail)) if t.startswith("[voice:")), "")
    while text:
        lines, end = rows(text, writer.used, writer.row, variable=writer.variable)
        if end == 0:
            if not paged:
                raise Overflow("more than four rows")
            writer.page(idle)
            continue
        if end < len(text):
            if not paged:
                raise Overflow("more than four rows")
            end = cut(text, end)
            lines = rows(text[:end], writer.used, writer.row, variable=writer.variable)[0]
        while lines and not lines[-1]:
            lines.pop()
        draw(writer, lines)
        text = text[end:]
        while text and text[0] is None:
            text = text[1:]
        if text:
            writer.page(idle)
    staging(writer, p.tail, followed)
    writer.flush()


# page and the commands that call 800168D4 clear the box. After an end or a jump the next text starts in a new one.
ENDS = re.compile(r"\[(?:page|end|cmd:(?:05|26|28|90)|chain:[^\]]*|label:[^\]]*)\]")

# Commands that write runtime values into the script's [reset] buffer: worst-case column width.
# cmd:15 (0x8001C150 -> 0x8001CAA8): up to 6 fullwidth digits (12 cols).
# cmd:08 (0x8001BF84): 20-byte news_titles entry (10 paired cells = 20 cols).
VALUE_COLS = {"[cmd:15]": 12, "[cmd:08]": 20}


def script(layout, by_id, english, names):
    """The whole script as a token list. english maps a row to its translated core."""
    writer = Writer()
    for n, part in enumerate(layout):
        if part in by_id:
            row = by_id[part]
            rest = layout[n+1:n+3]
            followed = len(rest) == 2 and rest[1] in by_id and not ENDS.search(rest[0])
            try:
                entry(writer, row, english(row), names, row["box"] != "museum", followed)
            except Overflow as e:
                raise Overflow(f"{row['id']}: {e}") from None
            continue
        for item in form.items(part):
            if item == "　":
                writer.blank()
            elif item == "[n]":
                writer.newline()
            else:
                writer.out.append(item)
                if item.startswith("[color:"):
                    writer.colour = int(item[7])
                if item in VALUE_COLS:
                    writer.reserve(VALUE_COLS[item])
                if ENDS.fullmatch(item):
                    writer.clear()
    return writer.out


def encode(tokens, codec):
    data = bytearray()
    for token in tokens:
        if token.startswith("["):
            data += codec.encode(markers.name_operand(token), "dialogue")
        elif token.isascii():
            data += latin.pairs(token)
        else:
            data += codec.sjis.encode(token)
    return bytes(data)
