"""Full LZSS roundtrips for the compressed translation sources (check.py --compression)."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import build
import disc
import lzss


class TestCompression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = disc.unpack(build.ROM)
        cls.exe = files[disc.EXE]
        cls.cdimg = files[disc.CDIMG]

    def entry(self, index):
        words = struct.unpack_from("<16I", self.exe, 0xA676C + 64 * index)
        start = ((words[0] & 0xFFFFF) - disc.CDIMG.lba) * disc.DATA
        end = start + (words[0] >> 20) * disc.DATA
        return memoryview(self.cdimg)[start:end], words[2::2]

    def roundtrip(self, data, offset):
        raw, _ = lzss.decompress(data, offset)
        packed = lzss.compress(raw)
        self.assertEqual(lzss.decompress(packed), (raw, len(packed)))
        return len(raw)

    def test_scripts(self):
        count = total = 0
        for offset in struct.unpack_from("<100I", self.exe, 0x98E4C):
            total += self.roundtrip(self.exe, 0x98314 + offset)
            count += 1
        towns = struct.unpack_from("<16I", self.exe, 0xBA4)
        containers = list(zip(range(3, 34, 2), towns))
        containers.extend((i, 81 * disc.DATA) for i in range(35, 48, 2))
        containers.append((97, 70 * disc.DATA))
        for entry, base in containers:
            chunk, _ = self.entry(entry)
            for i, offset in enumerate(struct.unpack_from("<512I", chunk, base)):
                if i and not offset:
                    continue
                with self.subTest(entry=entry, script=i + 100):
                    total += self.roundtrip(chunk, base + 0x800 + offset)
                    count += 1
        self.assertEqual((count, total), (2532, 2278672))

    def test_tables_and_graphics(self):
        self.assertEqual(self.roundtrip(self.exe, 0x9B424), 2376)
        self.assertEqual(self.roundtrip(self.exe, 0x9BB2C), 16240)
        self.assertEqual(self.roundtrip(self.cdimg, 2245 * disc.DATA), 25620)
        self.roundtrip(self.exe, 0x9CB78)
        screens, _ = self.entry(97)
        for offset in struct.unpack_from("<7I", screens):
            self.roundtrip(screens, 0x80 + offset)
        # Loader opcode 0 decompresses a VRAM page. Repeated copies need
        # only one compressor run per distinct page.
        seen = set()
        for index in range(1, 108):
            chunk, commands = self.entry(index)
            for cmd in commands:
                if cmd >> 28 == 0:
                    offset = (cmd >> 16) * disc.DATA
                    with self.subTest(entry=index, offset=offset):
                        raw, _ = lzss.decompress(chunk, offset)
                        if raw not in seen:
                            seen.add(raw)
                            packed = lzss.compress(raw)
                            self.assertEqual(lzss.decompress(packed), (raw, len(packed)))
        self.assertGreater(len(seen), 0)
