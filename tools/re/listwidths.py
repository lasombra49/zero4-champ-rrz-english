"""Static width check for list tables: for each code reference of a table (inventory src), find the field width
the code sets nearby (`LDA #n / STA $56` within WINDOW bytes after the reference) and compare it with the
English of the table's list items (textfit px vs n * 12).
    python -X utf8 tools/re/listwidths.py [--all]   (--all also prints tables that fit)
Hits are leads, not proof: the item may be drawn with another $56 (check in game with tools/lua/overflow.lua)."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
WINDOW = 0x30


def main(show_all):
    import inventory
    import textfit
    rom = (ROOT / "rom" / "Zero 4 Champ RR (Japan) (Rev 1).sfc").read_bytes()
    tables, _, _ = inventory.build()
    for t in tables:
        if t["kind"] != "direct":
            continue
        tid = f"{t['table']:06X}"
        f = ROOT / "script" / f"{tid}.json"
        if not f.exists():
            continue
        segs = [s for s in json.loads(f.read_text(encoding="utf-8"))["segments"] if s.get("list") and s["en"]]
        if not segs:
            continue
        widths = sorted(((max(textfit.text_w(p) for p in re.split(r"\{br\}|\{c05\}", s["en"]) if p), s["id"], s["en"])
                         for s in segs), reverse=True)
        fields = set()
        for r in t["src"]:
            a = r["at"]
            blob = rom[a:a + WINDOW]
            for m in re.finditer(rb"\xA9(.)\x85\x56", blob, re.S):
                fields.add(m.group(1)[0])
        if not fields:
            continue
        px = min(fields) * 12
        over = [w for w in widths if w[0] > px]
        if over or show_all:
            print(f"{tid}: $56 {sorted(fields)} = {px} px; widest {widths[0][0]} px; {len(over)} over")
            for w, i, e in over[:8]:
                print(f"    {i} {w:3d} px  {e!r}")


if __name__ == "__main__":
    main("--all" in sys.argv)
