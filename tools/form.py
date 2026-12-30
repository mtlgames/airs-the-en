"""Translator form of a dialogue entry: the words without the staging codes around them.

    raw   [voice:0][color:6]ゴウ[n]よう、[name:A]..[name:F]！[voice:5]
    parts prefix "[voice:0]", header "ゴウ", lead "", colour 7, core "よう、{hero}！", tail "[voice:5]"

script/*.json keeps the raw Japanese, and only the English core in "en". fit.py puts the original staging back
around it, with the header's English from tbl/speakers.tsv, and wraps it to the box. A line break in the
English is the translator's deliberate one."""
from dataclasses import dataclass
import re

from check_rom import ROOT

TOKEN = re.compile(r"\[[^\]\n]*\]|\{[a-z]+\}")
ITEM = re.compile(r"\[[^\]\n]*\]|\{[a-z]+\}|.", re.S)
NAMES = {"{hero}": "ABCDEF", "{girl}": "GHIJKL", "{pet}": "MNOPQR", "{ship}": "STUVWX"}
SPANS = {name: "".join(f"[name:{c}]" for c in letters) for name, letters in NAMES.items()}
PLAIN = 7  # colour 7 is the box's own white. [n] goes back to it.
STAGE = r"\[(?:voice|speed|screen|sound|wait)[^\]]*\]"
HEADER = re.compile(rf"^(?P<prefix>(?:{STAGE}|　)*)(?:\[color:6\])+(?P<name>(?:\[name:[ABC]\]|[^\[\]！：…]){{1,24}}?)"
                    rf"(?:\[color:7\])?\[n\]")
# Four lines lack the break after the label (or have a colon before it). The speech goes under the label like everywhere
# else. The Guuya's stays in the label's colour up to its own [n], as in the original.
STRAY = re.compile(rf"^(?P<prefix>(?:{STAGE}|　)*)(?:\[color:6\])+(?P<name>\{{[a-z]+\}}|グウヤ人(?=ギャウグ))(?:：\[n\])?")
LEAD = re.compile(rf"^(?:{STAGE}|\[n\]|\[color:\d\]|　)+")
TAIL = re.compile(rf"(?:{STAGE}|\[n\]|\[color:\d\]|　)+$")


@dataclass
class Parts:
    prefix: str
    header: str
    lead: str
    colour: int
    core: str
    tail: str


def items(text):
    return ITEM.findall(text)


def visible(text):
    return TOKEN.sub(lambda m: m[0] if m[0] in NAMES else "", text)


def parts(jp):
    for name, span in SPANS.items():
        jp = jp.replace(span, name)
    prefix = header = lead = tail = ""
    if m := HEADER.match(jp):
        prefix, header, jp = m["prefix"], m["name"], jp[m.end():]
    elif m := STRAY.match(jp):
        prefix, header = m["prefix"], m["name"]
        jp = ("" if header in NAMES else "[color:6]") + jp[m.end():]
    if m := LEAD.match(jp):
        lead, jp = m[0], jp[m.end():]
    if m := TAIL.search(jp):
        tail, jp = m[0], jp[:m.start()]
    start = PLAIN
    for token in TOKEN.findall(lead):
        start = PLAIN if token == "[n]" else int(token[7]) if token.startswith("[color:") else start
    colour, core = colours(jp, start)
    strip = lambda s: re.sub(r"\[color:\d\]", "", s)
    return Parts(prefix, header, strip(lead), colour, core, strip(tail))


def colours(text, start):
    """(base colour, text): the box colour when it is one colour throughout, else 7 with each span marked once."""
    now, out, seen = start, [], set()
    for item in items(text):
        if item.startswith("[color:"):
            now = int(item[7])
        else:
            shown = not item.startswith("[") and item != "　"
            if shown:
                seen.add(now)
            out.append((item, now if shown else None))
            if item == "[n]":
                now = PLAIN
    if len(seen) == 1:
        return seen.pop(), "".join(i for i, _ in out)
    result, cur, held = [], PLAIN, []
    for item, colour in out:
        if colour is None:
            held.append(item)
            continue
        if colour != cur:
            code = f"[color:{colour}]"
            result += [code, *held] if colour == PLAIN else [*held, code]
            cur = colour
        else:
            result += held
        held = []
        result.append(item)
    return PLAIN, "".join(result + (["[color:7]"] if cur != PLAIN else []) + held)


def choice(jp):
    """(first row used, core) of a choice box: one line per 16-cell row. The hand picks rows, so they can't move."""
    rows, col = [""], 0
    for name, span in SPANS.items():
        jp = jp.replace(span, name)
    for item in items(jp):
        if item == "[n]":
            rows.append("")
            col = 0
        elif not item.startswith("["):
            rows[-1] += item
            col += 6 if item in NAMES else 1
            if col >= 16:
                rows.append("")
                col = 0
    rows = [r.strip("　") for r in rows]
    used = [i for i, r in enumerate(rows) if r]
    if not used or used[-1] - used[0] + 1 != len(used) or used[-1] > 3:
        raise ValueError(f"unexpected choice layout {jp!r}")
    return used[0], "[n]".join(r for r in rows if r)


def speakers():
    """{Japanese header: English}. Name slots pass through."""
    path = ROOT / "tbl/speakers.tsv"
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:] if line]
    return {r[0]: r[1] for r in rows} | {name: name for name in NAMES}
