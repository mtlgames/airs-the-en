"""check.py: the repo's one-command check (the pre-commit hook runs it): every test in tests/.

Phase 6 adds `batches.py check` here."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests"],
                            cwd=ROOT).returncode)
