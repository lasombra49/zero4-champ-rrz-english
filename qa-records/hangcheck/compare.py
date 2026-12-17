"""Compare each scene's run on the English and Japanese ROMs (work/qa/pp_en, pp_jp; probe work/pp/vmstale.lua).

Per scene: the message segments the text VM started, in order (EN pointers mapped through build/segs.json), STALE
reads (a pointer the build missed), and whether the last frames stand still while the JP's still move.
Verdicts:  same      EN reached the same messages in the same order (prefix of the longer list)
           short     EN reached fewer messages but in the same order (longer English text, same frame budget)
           DIVERGE   a different message at the same position: look at it
           STALE     a read in an emptied old text region
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
segs = json.loads((ROOT / "build" / "segs.json").read_text())


def msgs(log, en):
    out = []
    for m in re.finditer(r"VM f(\d+) ptr=([0-9A-F]{6})", log):
        p = m[2]
        if en:
            s = segs.get(p)
        else:
            a = int(p, 16)
            s = f"{a - 0xC00000:06X}" if a >= 0xC00000 else None
        if s and (not out or out[-1] != s):
            out.append(s)
    return out


def still(d):
    fs = sorted(d.glob("f0*.png"))[-4:]
    if len(fs) < 2:
        return False
    ims = [Image.open(f).convert("RGB") for f in fs]
    return all(ImageChops.difference(ims[0], im).getbbox() is None for im in ims[1:])


rows = []
for d in sorted((ROOT / "work" / "qa" / "pp_en").iterdir()):
    j = ROOT / "work" / "qa" / "pp_jp" / d.name
    if not (d / "log.txt").exists() or not (j / "log.txt").exists():
        continue
    le, lj = (d / "log.txt").read_text(), (j / "log.txt").read_text()
    me, mj = msgs(le, True), msgs(lj, False)
    n = min(len(me), len(mj))
    if "STALE" in le:
        v = "STALE"
    elif me[:n] != mj[:n]:
        v = "DIVERGE"
    elif len(me) < len(mj):
        v = "short"
    else:
        v = "same"
    rows.append((d.name, v, len(me), len(mj), still(d), still(j), me[:n] != mj[:n] and
                 next(i for i in range(n) if me[i] != mj[i])))
for r in rows:
    print("\t".join(map(str, r)))
print("summary:", {v: sum(1 for r in rows if r[1] == v) for v in ("same", "short", "DIVERGE", "STALE")},
      file=sys.stderr)
