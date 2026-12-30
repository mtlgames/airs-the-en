"""The movie codec against the original disc, and the subtitle table's limits."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import disc
import movies


def load(movie, number):
    """(bitstream, sectors) of one frame of the original."""
    parts = []
    with movies.ROM.open("rb") as f:
        # frames are 10 sectors apart, audio included
        start = movies.MOVIES[movie][1][0] + max(0, number * 10 - 20)
        f.seek(start * disc.RAW)
        for _ in range(60):
            user = f.read(disc.RAW)[24:2072]
            if user[:4] == b"\x60\x01\x01\x80" and struct.unpack("<I", user[8:12])[0] == number + 1:
                parts.append(user)
    size = struct.unpack("<I", parts[0][12:16])[0]
    return b"".join(p[32:] for p in parts)[:size], len(parts)


class TestMovies(unittest.TestCase):
    def test_form1_many_matches_the_disc(self):
        with movies.ROM.open("rb") as f:
            f.seek(movies.MOVIES["s1"][1][0] * disc.RAW)
            sectors = [f.read(disc.RAW) for _ in range(64)]
        sectors = [s for s in sectors if not s[18] & 0x20]
        self.assertEqual(disc.form1_many([s[:24] for s in sectors], [s[24:2072] for s in sectors]), sectors)

    def test_frames_parse_like_the_header_says(self):
        for movie in movies.MOVIES:
            data, _ = load(movie, 200)
            bits = movies.to_bits(data[8:])
            end = movies.split(bits)[-1]
            self.assertEqual(movies.words(bits[:end]), struct.unpack("<H", data[:2])[0], movie)
            self.assertEqual(movies.to_bytes(bits), data[8:])

    def test_only_text_blocks_change(self):
        data, sectors = load("s1", 150)
        new = movies.frame(data, sectors, 150, movies.layout(movies.cues()["s1"]))
        self.assertLessEqual(len(new), sectors * movies.CHUNK)
        old, new = movies.to_bits(data[8:]), movies.to_bits(new[8:])
        a, b = movies.split(old), movies.split(new)
        changed = {n % movies.ROWS for n in range(300) if old[a[n]:a[n + 1]] != new[b[n]:b[n + 1]]}
        self.assertTrue(changed and min(changed) >= movies.CLEAR // 16, changed)

    def test_every_copy_is_the_same_movie(self):
        with movies.ROM.open("rb") as f:
            for movie, (count, copies) in movies.MOVIES.items():
                for at in (0, count // 2, count - 2):
                    seen = set()
                    for lba in copies:
                        f.seek((lba + at) * disc.RAW + 24)
                        seen.add(f.read(disc.DATA))
                    self.assertEqual(len(seen), 1, (movie, at))

    def test_captions_may_not_collide(self):
        row = (10, 12, 20, 24, "1", "c", "In this world,")
        for later in ((24, 28, 40, 44, "1", "c", "a race"), (10, 12, 20, 24, "1", "150", "a race")):
            with self.assertRaises(ValueError):
                movies.layout([row, later])
        movies.layout([row, (25, 28, 40, 44, "1", "c", "a race"), (10, 12, 20, 24, "2", "c", "a race")])

    def test_table(self):
        for movie, rows in movies.cues().items():
            for first, full, last, gone, *_ in movies.layout(rows):
                self.assertTrue(0 <= first <= full <= last <= gone, (movie, first))


if __name__ == "__main__":
    unittest.main()
