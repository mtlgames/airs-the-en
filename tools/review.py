"""Independent translation reviews by the review agent of docs/decisions.md (D13), several at a time.

    python -X utf8 tools/review.py batch b017 b018 ..      one review per group of up to 3 batches -> work/review/<first>.md
    python -X utf8 tools/review.py story CHAPTER.txt ..    one story review per chapter file -> work/qa/story/reports/
    python -X utf8 tools/review.py fixes REPORT.md ..      the reports' lines as work/tl/fix_<name>.tsv: read them,
                                                           drop the bad ones, then batches.py fix

Up to 4 reviews run at once. A report that never reached the end of its file is reported as FAILED."""
from concurrent.futures import ThreadPoolExecutor
import re
import subprocess
import sys

from check_rom import ROOT
from skill import SKILL

AGENT = "claude:claude-sonnet-5-6"
LINE = re.compile(r"^\s*[-*]\s*`?([A-Za-z0-9]+(?:_[A-Za-z0-9]+)+)`?\s*\|(.*?)\|\s*(.+?)\s*$")


def ask(brief, source, out, agent=AGENT):
    """(name, problem or '')"""
    prompt = (f"{(ROOT / brief).read_text(encoding='utf-8')}\n\n## Dispatch\nRepo root: the current directory. Read "
              f"docs/style-reference.md, glossary.md and docs/synopsis.md first. The lines to review are in "
              f"{source.relative_to(ROOT).as_posix()} (UTF-8, {len(source.read_text(encoding='utf-8').splitlines())} lines). "
              "Read it in parts of about 150 lines (using offset/limit) until you reach `## END - N entries`.\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/review_agent.py", agent, "--out", str(out)],
                          input=prompt, text=True, encoding="utf-8", capture_output=True, cwd=ROOT)
    if done.returncode or not out.exists():
        return source.stem, f"FAILED: {(done.stderr or done.stdout)[-300:]}"
    want = int(re.search(r"## END - (\d+) entries", source.read_text(encoding="utf-8"))[1])
    read = re.search(r"entries read:\D*(\d+)", out.read_text(encoding="utf-8"), re.I)
    return source.stem, "" if read and int(read[1]) >= want else f"FAILED: read {read and read[1]} of {want}"


def findings(report):
    """{'critical'|'important'|'minor': [(id, problem, English)]}"""
    found, level = {"critical": [], "important": [], "minor": []}, None
    for line in report.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            level = next((k for k in found if k in line.lower()), None)
        elif level and (m := LINE.match(line)):
            found[level].append((m[1], m[2].strip(), m[3].strip("` ")))
    return found


def run(jobs, workers=4):
    bad = 0
    with ThreadPoolExecutor(workers) as pool:
        for (name, problem), (_, _, out) in zip(pool.map(lambda j: ask(*j), jobs), jobs):
            count = {k: len(v) for k, v in findings(out).items()} if out.exists() else {}
            print(name, problem or "ok", count, flush=True)
            bad += bool(problem)
    return 1 if bad else 0


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    kind, names = argv[0], argv[1:]
    if kind == "batch":
        jobs = []
        for i in range(0, len(names), 3):
            source = ROOT / f"work/review/{names[i]}.txt"
            subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", *names[i:i + 3], "--out",
                            str(source.relative_to(ROOT))], cwd=ROOT, check=True, capture_output=True)
            jobs.append(("docs/reviewer-brief.md", source, source.with_suffix(".md")))
        return run(jobs)
    if kind == "story":
        return run([("docs/story-reviewer-brief.md", ROOT / n, ROOT / f"work/qa/story/reports/{(ROOT / n).stem}.md") for n in names])
    if kind == "fixes":
        for n in names:
            report = ROOT / n
            found = findings(report)
            rows = {k: en for level in ("minor", "important", "critical") for k, _, en in found[level]}
            out = ROOT / f"work/tl/fix_{report.stem}.tsv"
            out.write_text("".join(f"{k}\t{en}\n" for k, en in rows.items()), encoding="utf-8", newline="\n")
            print(f"{out.name}: {len(rows)} fixes")
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
