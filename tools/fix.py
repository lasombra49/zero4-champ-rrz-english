"""Apply review fixes from one TSV that spans tables: python tools/fix.py work/review/rNN.tsv
Lines `id<TAB>English`; each id is routed to the table that holds it, then merged with the same validation as
`batches.py merge --partial` (splices, fit, encodable). Nothing is written if any table fails."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(path):
    owner = {}
    for f in (ROOT / "script").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        for s in d["segments"]:
            owner[s["id"]] = d["table"]
    groups = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        i = line.split("\t", 1)[0].strip()
        if i not in owner:
            sys.exit(f"unknown id {i}")
        groups.setdefault(owner[i], []).append(line)
    tl = ROOT / "work" / "tl"
    tl.mkdir(parents=True, exist_ok=True)
    files = []
    for t, lines in groups.items():
        p = tl / f"{t}.fix.tsv"
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        files.append(p)
    bat = [sys.executable, "-X", "utf8", str(ROOT / "tools" / "batches.py")]
    if any(subprocess.run(bat + ["check", str(p), "--partial"]).returncode for p in files):
        sys.exit("not merged: fix the errors above")
    for p in files:
        subprocess.run(bat + ["merge", str(p), "--partial"], check=True, stdout=subprocess.DEVNULL)
    print(f"merged {sum(len(v) for v in groups.values())} fixes into {len(files)} tables")


if __name__ == "__main__":
    main(sys.argv[1])
