"""check.py: the repo's one-command check (the pre-commit hook runs it): every test in tests/ and the shipped English.

Each test file runs in its own process, all at once. Use --compression to also recompress the full script and
texture corpus."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def run(part):
    name, command = part
    done = subprocess.run([sys.executable, "-X", "utf8", *command], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return name, done.returncode, (done.stdout + done.stderr).strip()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compression", action="store_true", help="include slow LZSS corpus roundtrips")
    args = parser.parse_args()
    files = sorted((ROOT / "tests").glob("*.py" if args.compression else "test*.py"))
    parts = [(f.name, ["-m", "unittest", "discover", "-s", "tests", "-p", f.name]) for f in files]
    parts.append(("batches.py check", ["tools/batches.py", "check"]))
    failed = 0
    with ThreadPoolExecutor(min(len(parts), max(2, (os.cpu_count() or 2) // 2))) as pool:
        for name, code, output in pool.map(run, parts):
            failed += bool(code)
            print(f"{'FAIL' if code else 'ok':4} {name}: {output if code else output.splitlines()[-1] if output else ''}")
    sys.exit(1 if failed or not files else 0)
