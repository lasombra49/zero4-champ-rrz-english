"""Compact JP/EN pairs for a tone review: python tools/review_dump.py TABLE [TABLE..] | --list
One segment per two lines: `id  JP` then `    EN`. {br} -> ' / ', {end} -> ' ¶ ', terminators dropped.
Fixes go in work/tl/<TABLE>.fix.tsv (id<TAB>English) and in with `tools/batches.py merge <file> --partial`."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def clean(s):
    s = re.sub(r"\{(eom|br)\}$", "", s or "")
    return s.replace("{br}", " / ").replace("{end}", " ¶ ").replace("{sp2}", "").replace("　", " ")


def main(a):
    files = sorted((ROOT / "script").glob("*.json"))
    if a == ["--list"]:
        for f in files:
            d = json.loads(f.read_text(encoding="utf-8"))
            segs = d["segments"]
            done = sum(bool(s.get("en")) for s in segs)
            chars = sum(len(s["jp"]) for s in segs)
            print(f"{d['table']} {d['kind']:7} {done:4}/{len(segs):<4} jpchars {chars}")
        return
    for t in a:
        d = json.loads((ROOT / "script" / f"{t}.json").read_text(encoding="utf-8"))
        print(f"## {t} ({d['kind']})")
        for s in d["segments"]:
            print(f"{s['id']}  {clean(s['jp'])}\n    {clean(s.get('en')) or '<untranslated>'}")


if __name__ == "__main__":
    main(sys.argv[1:])
