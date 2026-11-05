"""Show where kanji are used in the script, to confirm a reading by context.

    python -X utf8 tools/re/kanji_ctx.py 01D 162 [--n 4]    # kanji font indices (code - 0x100)
    python -X utf8 tools/re/kanji_ctx.py --unread            # every used glyph still written {kNNN}

Each index is temporarily written as ◆ so it stands out against its neighbours.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from tbl import Table  # noqa: E402


def messages(z, t):
    seen = set()
    for i in range(0x0F4A41, 0x0F4A41 + 3 * 4510, 3):
        e = (z[i + 2] & 0x3F) << 16 | int.from_bytes(z[i:i + 2], "little")
        if e not in seen:
            seen.add(e)
            yield e, t.decode(z, e, maxlen=4000)[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("idx", nargs="*")
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--unread", action="store_true")
    a = ap.parse_args()
    lines = (ROOT / "tbl" / "jp.tbl").read_text(encoding="utf-8").splitlines()
    want = {int(i, 16) + 0x100 for i in a.idx}
    lines = [f"{c:04X}=◆{c - 0x100:03X}" if any(l.startswith(f"{c:04X}=") for l in [ln]) else ln
             for ln in lines for c in [int(ln[:4], 16) if re.match(r"[0-9A-F]{4}=", ln) else -1]] if want else lines
    lines = [ln if not re.match(r"[0-9A-F]{4}=◆", ln) or int(ln[:4], 16) in want else
             re.sub(r"=◆.*", "=" + orig, ln)
             for ln, orig in zip(lines, (ROOT / "tbl" / "jp.tbl").read_text(encoding="utf-8").splitlines()
                                 and [o.split("=", 1)[1] if "=" in o else "" for o in
                                      (ROOT / "tbl" / "jp.tbl").read_text(encoding="utf-8").splitlines()])]
    t = Table(lines)
    z = (ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc").read_bytes()
    pat = re.compile(r"◆([0-9A-F]{3})" if want else r"\{k([0-9A-F]{3})\}")
    hits = {}
    for e, n in messages(z, t):
        s = t.decode(z, e, length=n)[0].replace("{br}", " ").replace("{br24}", " ")
        for m in pat.finditer(s):
            hits.setdefault(m[1], []).append(s[max(0, m.start() - 14):m.end() + 14])
    for k in sorted(hits):
        print(f"{k} x{len(hits[k])}: " + " | ".join(hits[k][:a.n]))


if __name__ == "__main__":
    main()
