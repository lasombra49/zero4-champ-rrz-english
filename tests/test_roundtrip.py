"""Roundtrip: the extracted Japanese in script/ re-encodes to the ROM's exact bytes, region by region, and every
used table entry points at the start of a segment. Skips (exit 0) when the ROM is absent."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

if not (ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc").exists():
    print("skip: no ROM")
    sys.exit(0)

import inventory  # noqa: E402

entries, segs = inventory.build()
script = {}
for f in (ROOT / "script").glob("*.json"):
    for s in json.loads(f.read_text(encoding="utf-8"))["segments"]:
        assert s["id"] not in script, f"duplicate id {s['id']}"
        script[s["id"]] = s
bad = 0
want = {f"{s['start']:06X}" for s in segs}
missing, extra = want - set(script), set(script) - want
if missing or extra:
    print(f"script/ out of date: missing {sorted(missing)[:5]}, extra {sorted(extra)[:5]} (run tools/extract.py --force)")
    bad += 1
for start, end in inventory.regions(segs):
    data = b"".join(inventory.JP.encode(script[f"{s['start']:06X}"]["jp"]) for s in segs
                    if start <= s["start"] < end and f"{s['start']:06X}" in script)
    if data != inventory.ROM[start:end]:
        i = next((n for n, (a, b) in enumerate(zip(data, inventory.ROM[start:end])) if a != b), min(len(data), end - start))
        print(f"region {start:06X}-{end:06X}: mismatch at {start + i:06X}")
        bad += 1
starts = {s["start"] for s in segs}
for k, e in enumerate(entries):
    if e is not None and e not in starts:
        print(f"entry {k} -> {e:06X} is not a segment start")
        bad += 1
print(f"roundtrip: {len(segs)} segments, {len(inventory.regions(segs))} regions, {bad} problems")
sys.exit(1 if bad else 0)
