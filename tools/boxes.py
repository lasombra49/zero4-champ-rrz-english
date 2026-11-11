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
    "68,169": ("dialogue", 175, 3),      # 176+ px: white bar on the frame (QA 2026-11-11); waits: textfit ARROW_PX
    "12,169": ("dialogue_noportrait", 234, 3),
    "72,169": ("shop_prompt", 174, 3),
    "68,185": ("save_prompt", 178, 1),
    "178,10": ("menu_panel", 70, 6),      # interior ends at x 247; 70 px = ink to x 246 (advance has +1)
    "10,16": ("price_list", 152, 9),
    "16,20": ("mini_prose", 224, 8),
    "16,19": ("mini_prose", 224, 8),
    "64,80": ("mini_title", 176, 1),
    # RPG windows (2026-11-05: original-ROM runs from a dungeon state, tools/lua/boxshot.lua; ruler lines on the
    # first two, the rest measured from screenshots: origin to the inside of the frame)
    "10,170": ("rpg_field", 236, 3),       # dungeon / town dialogue
    "16,14": ("rpg_battle", 228, 1),       # battle message bar
    "144,14": ("rpg_command", 98, 1),      # battle command / spell name box
    "192,12": ("rpg_title", 52, 1),        # menu page title (道具)
    "16,42": ("rpg_label", 34, 3),         # status labels (name / job / level)
    "16,106": ("rpg_label", 34, 8),        # status labels (HP / MP / attack ...)
    "64,58": ("rpg_value", 50, 2),         # status values (job)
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


def merge_rpg():
    """Add boxes seen in runs on the ORIGINAL ROM (ptr = the segment id itself): work/qa/rpg/*/log.txt, e.g.
    emu.py on the Japanese ROM from an RPG state with --script tools/lua/boxshot.lua. Keeps every existing row."""
    d = json.loads(OUT.read_text(encoding="utf-8"))
    ids = {s["id"] for f in (ROOT / "script").glob("*.json")
           for s in json.loads(f.read_text(encoding="utf-8"))["segments"]}
    seen = {}
    for log in sorted((ROOT / "work" / "qa" / "rpg").glob("*/log.txt")):
        for p, x, y in re.findall(r"BOX ([0-9A-F]{6}) (\d+) (\d+)", log.read_text(errors="replace")):
            sid = f"{int(p, 16) & 0x3FFFFF:06X}"
            if sid in ids and f"{x},{y}" in BOXES:
                seen.setdefault(sid, Counter())[f"{x},{y}"] += 1
    # RPG-region messages the event VM shows (Daisanji scenes: op 50 / 80) use the portrait dialogue box
    sys.path.insert(0, str(ROOT / "tools" / "re"))
    import evdis
    rom = (ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc").read_bytes()
    for a in evdis.all_msg_ops():
        i = 0x0F4A41 + evdis.w16(a + 2)
        sid = f"{(rom[i + 2] & 0x3F) << 16 | rom[i] | rom[i + 1] << 8:06X}"
        if sid in ids and int(sid, 16) < 0x0D0000:
            seen.setdefault(sid, Counter())[DEFAULT] += 1
    for k in range(16):          # car descriptions ($CC:06B2 near table): the dealer's no-portrait box
        o = 0x0C06B2 + 2 * k
        seen.setdefault(f"{0x0C0000 | rom[o] | rom[o + 1] << 8:06X}", Counter())["12,169"] += 1
    new = 0
    for sid, c in seen.items():
        if sid not in d["segments"]:
            d["segments"][sid] = c.most_common(1)[0][0]; new += 1
    d["boxes"] = BOXES
    d["segments"] = dict(sorted(d["segments"].items()))
    OUT.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{new} RPG segments added -> {OUT}")


def load():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    return d["boxes"], d["segments"]


def default_box(sid):
    """Box for a segment no sweep has shown: mini stories ($CD:0000-$CD:F755) use the prose screen; the RPG
    region ($CC:xxxx and below, own windows) is not measured yet (None); everything else the dialogue box."""
    a = int(sid, 16)
    if 0x0D0000 <= a < 0x0DF756:
        return "16,20"
    if a < 0x0D0000:            # RPG: paged dialogue -> the field box; names and labels stay unmeasured
        return "10,170" if re.search(r"\{(?:next|page)\}", _jp().get(sid, "")) else None
    return DEFAULT


_JP = {}


def _jp():
    if not _JP:
        for f in (ROOT / "script").glob("*.json"):
            for s in json.loads(f.read_text(encoding="utf-8"))["segments"]:
                _JP[s["id"]] = s["jp"]
    return _JP


def limits(sid):
    """(box name, max px per line, max lines) for a segment, or None for unmeasured RPG windows."""
    boxes, segs = load()
    k = segs.get(sid) or default_box(sid)
    return tuple(boxes[k]) if k else None


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stats"
    if cmd == "update":
        update()
    elif cmd == "rpg":
        merge_rpg()
    else:
        boxes, segs = load()
        c = Counter(segs.values())
        for k, n in c.most_common():
            print(f"{k:8s} {boxes.get(k, ['?'])[0]:20s} {n}")
