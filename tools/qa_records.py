"""Keep the QA gate records in git: work/ is ignored (screenshots hold the game's art), so the small text files
that prove a review happened are copied to qa-records/ (tracked) and can be put back after a workspace reset.

    python3 -X utf8 tools/qa_records.py save      work/qa/**/manifest.tsv + verdicts/*.tsv + chunks -> qa-records/
    python3 -X utf8 tools/qa_records.py restore   qa-records/ -> work/qa/ (never overwrites a newer file)

Run `save` after every review round and commit qa-records/ with it (standing rule, AGENTS.md). Screenshots are not
copied: a restored manifest still names their hashes, so qa_gate.py check needs the sheets re-shot to pass, but the
verdicts and what they covered survive.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "qa"
KEEP = ROOT / "qa-records"
PATTERNS = ["**/manifest.tsv", "**/verdicts/*.tsv", "**/chunks/*.txt"]


def files(base):
    out = set()
    for p in PATTERNS:
        out |= {f for f in base.glob(p) if f.is_file()}
    return sorted(out)


def copy(src_base, dst_base):
    n = 0
    for f in files(src_base):
        d = dst_base / f.relative_to(src_base)
        if d.exists() and d.stat().st_mtime >= f.stat().st_mtime and d.read_bytes() == f.read_bytes():
            continue
        if d.exists() and d.stat().st_mtime > f.stat().st_mtime:
            print(f"kept newer {d.relative_to(ROOT)}")
            continue
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, d)
        n += 1
    return n


def main(argv):
    if argv[:1] == ["save"]:
        print(f"qa_records: {copy(WORK, KEEP)} file(s) saved to {KEEP.relative_to(ROOT)}/ (commit it)")
    elif argv[:1] == ["restore"]:
        print(f"qa_records: {copy(KEEP, WORK)} file(s) restored to {WORK.relative_to(ROOT)}/")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
