"""Original text codecs. Only the dialogue interpreter consumes control arguments."""
import re
import struct

from tbl import Table

# Opcode, readable token and total bytes including the opcode (docs/re/text.md).
COMMANDS = {
    0x814F: ("portrait", 10), 0x8159: ("event", 10), 0x815E: ("chain", 10),
    0x8162: ("cmd", 6), 0x818F: ("n", 2), 0x8191: ("screen", 4),
    0x8194: ("color", 4), 0x8197: ("page", 2), 0x8199: ("wait", 2),
    0x819A: ("name", 4), 0x819B: ("speed", 6), 0x819C: ("mode", 4),
    0x819E: ("sub", 6), 0x819F: ("sound", 10), 0x81A0: ("item", 10),
    0x81A6: ("facility", 10), 0x81A7: ("voice", 4),
    0x83BF: ("label", 6), 0x83C0: ("jump", 6), 0x83C1: ("choose", 4),
    0x83C2: ("condition1", 2), 0x83C3: ("end", 2), 0x83C6: ("condition2", 2),
    0x83CA: ("clock", 2), 0x83CE: ("choices", 2),
    0x8754: ("reset", 2), 0x8755: ("flag", 10), 0x8756: ("time", 20),
    0x8757: ("funds", 14), 0x8758: ("set", 10), 0x8759: ("clear", 10),
    0x875A: ("fame", 10), 0x875B: ("air", 14), 0x875C: ("day", 10),
    0x875D: ("held", 10),
}
INLINE = {"n", "voice", "name", "color", "speed", "wait", "screen", "sound"}
TOKEN = re.compile(r"\[([a-z0-9]+)(?::([^\]]+))?\]")
ASCII = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-"
WIDE = "".join(chr(ord(c) + 0xFEE0) for c in ASCII)
NARROW_ARGS = str.maketrans(WIDE, ASCII)
WIDEN_ARGS = str.maketrans(ASCII, WIDE)


def control_size(code, data, pos):
    if code == 0x875C and data[pos+2:pos+4] == b"\x82\x4f":
        return 20
    return COMMANDS[code][1]


def swap_words(data):
    if len(data) % 2:
        raise ValueError("partial SJIS word")
    result = bytearray(len(data))
    result[::2], result[1::2] = data[1::2], data[::2]
    return bytes(result)


def tables(exe, words):
    """Thingy tables for all SJIS words present, and the EXE's sprite index map."""
    sjis = []
    for word in sorted(words | COMMANDS.keys()):
        glyph = "♥" if word == 0x8187 else word.to_bytes(2, "big").decode("cp932")
        sjis.append(f"{word:04X}={glyph}")
    sprite = []
    for i, word in enumerate(struct.unpack_from("<248H", exe, 0xB1FCC)):
        glyph = r"\s" if word == 0x8280 else word.to_bytes(2, "big").decode("cp932")
        sprite.append(f"{i:02X}={glyph}")
    return {"jp": sjis, "bitmap": sprite}


class Codec:
    def __init__(self, lines):
        self.sjis = Table(lines["jp"])
        self.sprite = Table(lines["bitmap"])
        self.ops = {name: code.to_bytes(2, "big") for code, (name, _) in COMMANDS.items()}

    def fixed(self, raw, encoding):
        if encoding == "le":
            raw = swap_words(raw)
        table = self.sprite if encoding == "bitmap" else self.sjis
        text, used = table.decode(raw, length=len(raw))
        if used != len(raw):
            raise ValueError("short decode")
        # 8754 is a blank cell here, not the dialogue reset instruction.
        return text.translate({ord("Ⅰ"): "[pad]"}) if encoding == "le" else text

    def encode(self, text, encoding):
        if encoding == "bitmap":
            return self.sprite.encode(text)
        if encoding == "le":
            return swap_words(self.sjis.encode("Ⅰ".join(text.split("[pad]"))))
        if encoding == "be":
            return self.sjis.encode(text)
        if encoding != "dialogue":
            raise ValueError(encoding)
        result = bytearray()
        pos = 0
        for match in TOKEN.finditer(text):
            result.extend(self.sjis.encode(text[pos:match.start()]))
            name, args = match.groups("")
            op = self.ops[name] + self.sjis.encode(args.translate(WIDEN_ARGS))
            if len(op) != control_size(int.from_bytes(op[:2], "big"), op, 0):
                raise ValueError(f"wrong argument length for {match[0]}")
            result.extend(op)
            pos = match.end()
        result.extend(self.sjis.encode(text[pos:]))
        return bytes(result)

    def dialogue(self, raw, counts):
        """Yield byte offset, control name (None for literal text), printable token."""
        if len(raw) % 2:
            raise ValueError("partial dialogue word")
        start = pos = 0
        while pos < len(raw):
            code = (raw[pos] << 8) | raw[pos+1]
            if code not in COMMANDS:
                counts["glyphs"] += 1
                pos += 2
                continue
            if pos > start:
                yield start, None, self.fixed(raw[start:pos], "be")
            counts["ops"] += 1
            name = COMMANDS[code][0]
            end = pos + control_size(code, raw, pos)
            if end > len(raw):
                raise ValueError(f"truncated {name} at {pos:#x}")
            args = self.fixed(raw[pos+2:end], "be").translate(NARROW_ARGS)
            yield pos, name, f"[{name}:{args}]" if args else f"[{name}]"
            pos = start = end
        if pos > start:
            yield start, None, self.fixed(raw[start:], "be")
