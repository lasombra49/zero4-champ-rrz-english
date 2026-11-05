"""Width gate data: which text box each segment is drawn in, and each box's measured limits.

    python3 -X utf8 tools/boxes.py update   read the marker sweep logs (warp.py sweep --rom build/marker.sfc
                                            --tag marker --script tools/lua/boxlog.lua) -> tools/boxes.json
    python3 -X utf8 tools/boxes.py stats    boxes, segment counts, segments never seen in a sweep

Box limits were measured in-game on 2026-11-05 with ruler lines (build.py --try, docs/re/text.md "Width gate"):
pixels from the box's own text origin to the inside of its frame; text past it draws over the frame or wraps
around the 256 px bitmap to the left edge of the screen (no clipping). The overflow lint uses these.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tools" / "boxes.json"
# origin "x,y" -> (name, max px per line, max lines per page)
BOXES = {
    "68,169": ("dialogue", 178, 3),
    "12,169": ("dialogue_noportrait", 234, 3),
    "72,169": ("shop_prompt", 174, 3),
    "68,185": ("save_prompt", 178, 1),
    "178,10": ("menu_panel", 70, 6),      # interior ends at x 247; 70 px = ink to x 246 (advance has +1)
    "10,16": ("price_list", 152, 9),
    "16,20": ("mini_prose", 224, 9),
    "16,19": ("mini_prose", 224, 9),
    "64,80": ("mini_title", 176, 1),
}
DEFAULT = "68,169"


def update():
    segs = json.loads((ROOT / "build" / "segs.json").read_text())   # from build.py --marker (same layout)
    seen = {}
    for log in sorted((ROOT / "work" / "qa" / "marker").glob("*/log.txt")):
        for p, x, y in re.findall(r"BOX ([0-9A-F]{6}) (\d+) (\d+)", log.read_text(errors="replace")):
            sid = segs.get(p)
            if sid:
                seen.setdefault(sid, Counter())[f"{x},{y}"] += 1
    out = {sid: c.most_common(1)[0][0] for sid, c in sorted(seen.items())}
    OUT.write_text(json.dumps({"_doc": __doc__.split("\n\n")[0], "boxes": BOXES, "segments": out}, indent=1,
                              ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(out)} segments mapped -> {OUT}")


def load():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    return d["boxes"], d["segments"]


def default_box(sid):
    """Box for a segment no sweep has shown: mini stories ($CD:0000-$CD:F755) use the prose screen; the RPG
    region ($CC:xxxx and below, own windows) is not measured yet (None); everything else the dialogue box."""
    a = int(sid, 16)
    if 0x0D0000 <= a < 0x0DF756:
        return "16,20"
    if a < 0x0D0000:
        return None
    return DEFAULT


def limits(sid):
    """(box name, max px per line, max lines) for a segment, or None for unmeasured RPG windows."""
    boxes, segs = load()
    k = segs.get(sid) or default_box(sid)
    return tuple(boxes[k]) if k else None


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stats"
    if cmd == "update":
        update()
    else:
        boxes, segs = load()
        c = Counter(segs.values())
        for k, n in c.most_common():
            print(f"{k:8s} {boxes.get(k, ['?'])[0]:20s} {n}")
