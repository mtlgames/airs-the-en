import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402


class CheckRom(unittest.TestCase):
    def listing(self, digest, name="tools/check_rom.py"):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = Path(d.name) / "rom.sha1"
        p.write_text(f"# comment\n{digest}  {name}\n", encoding="utf-8")
        return p

    def test_right_hash_passes(self):
        check_rom.check(self.listing(hashlib.sha1((ROOT / "tools/check_rom.py").read_bytes()).hexdigest()))

    def test_wrong_hash_and_missing_file_stop_the_build(self):
        with self.assertRaises(SystemExit):
            check_rom.check(self.listing("0" * 40))
        with self.assertRaises(SystemExit):
            check_rom.check(self.listing("0" * 40, "rom/none.bin"))
