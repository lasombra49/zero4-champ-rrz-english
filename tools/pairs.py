"""Review pairs per batch: python3 -X utf8 tools/pairs.py [BATCH ..] [--out work/review]

Writes work/review/<BATCH>.pairs.txt for a reviewer subagent (docs/reviewer-brief.md): every segment of the batch as
`>> id | JP` then `   EN`, with up to 2 neighbouring segments (address order, i.e. script order) before and after
as context (`   id | JP` / `   EN`, not to be reviewed). Batches: work/tl/batches.json, plus `pilot` (the ids of
work/tl/pilot_opening.tsv). With no BATCH: the pilot and every main batch.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def segments():
    segs = []
    for f in sorted((ROOT / "script").glob("*.json")):
        segs += json.loads(f.read_text(encoding="utf-8"))["segments"]
    segs.sort(key=lambda s: int(s["id"], 16))
    return segs


def batches():
    b = json.loads((ROOT / "work" / "tl" / "batches.json").read_text(encoding="utf-8"))
    pilot = [ln.split("\t")[0] for ln in (ROOT / "work" / "tl" / "pilot_opening.tsv").read_text(
        encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    return {"pilot": pilot, **b}


def dump(ids, segs):
    pos = {s["id"]: i for i, s in enumerate(segs)}
    want = sorted((pos[i] for i in ids), key=int)
    show = sorted({j for i in want for j in range(max(0, i - 2), min(len(segs), i + 3))})
    mine, out, last = set(want), [], None
    for j in show:
        if last is not None and j != last + 1:
            out.append("   ...")
        s = segs[j]
        mark = ">>" if j in mine else "  "
        out.append(f"{mark} {s['id']} | {s['jp']}")
        out.append(f"   {s.get('en') or '(untranslated)'}")
        last = j
    return "\n".join(out) + "\n"


def main(a):
    outdir = ROOT / (a[a.index("--out") + 1] if "--out" in a else "work/review")
    a = [x for i, x in enumerate(a) if x != "--out" and (i == 0 or a[i - 1] != "--out")]
    bs, segs = batches(), segments()
    names = a or ["pilot"] + [k for k in bs if k.startswith("main")]
    outdir.mkdir(parents=True, exist_ok=True)
    for n in names:
        p = outdir / f"{n}.pairs.txt"
        p.write_text(f"# {n}: {len(bs[n])} segments to review (>>); others are context\n" + dump(bs[n], segs),
                     encoding="utf-8")
        print(p.relative_to(ROOT))


if __name__ == "__main__":
    main(sys.argv[1:])
