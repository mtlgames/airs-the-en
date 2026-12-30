"""check.py: the repo's one-command check (the pre-commit hook runs it): every test in tests/.

Use --compression to also recompress the full script and texture corpus.
Phase 6 adds `batches.py check` here."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compression", action="store_true", help="include slow LZSS corpus roundtrips")
    args = parser.parse_args()
    pattern = "*.py" if args.compression else "test*.py"
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-p", pattern],
                            cwd=ROOT).returncode)
