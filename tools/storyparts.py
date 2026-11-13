"""Story-pass chapter files for the release gate (skill references/translation.md §Review).

    python3 -X utf8 tools/storyparts.py   -> work/qa/story/chapters/<part>.txt

Each part is a stretch of the script in address order (= story order within scenes; docs/story-reviewer-brief.md
"This game"), `>> id | JP: ...` / `   EN: ...`. The main story and RPG parts keep the boundaries of the
2026-11-11 story pass (work/review/story/); the mini stories are cut into parts of about 60 KB; the
Gambling Demon is one part from script/gamble/gamble.json. Then:
    qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "qa" / "story" / "chapters"
PARTS = [("main01", 0x0DF756, 0x0E1CCF), ("main02", 0x0E1CCF, 0x0E4C93), ("main03", 0x0E4C93, 0x0E7E62),
         ("main04", 0x0E7E62, 0x0EA5AD), ("main05", 0x0EA5AD, 0x0ECEA6), ("main06", 0x0ECEA6, 0x0F0000),
         ("main07", 0x0F0000, 0x0F24FD), ("main08", 0x0F24FD, 0x0F411E), ("main09", 0x0F411E, 0x0F4A2A),
         ("rpg01", 0x0C06E7, 0x0C2081), ("rpg02", 0x0C2081, 0x0C4105), ("rpg03", 0x0C4105, 0x0C703A),
         ("rpg04", 0x0C703A, 0x0CDE69), ("rpg05", 0x0CDE69, 0x0CF000)]
MINI = (0x0D0000, 0x0DF756, 60)


def main():
    segs = []
    for f in sorted((ROOT / "script").glob("*.json")):
        segs += json.loads(f.read_text(encoding="utf-8"))["segments"]
    segs.sort(key=lambda s: int(s["id"], 16))
    OUT.mkdir(parents=True, exist_ok=True)
    line = lambda s: f">> {s['id']} | JP: {s['jp']}\n   EN: {s['en']}\n"
    parts = [(name, [s for s in segs if lo <= int(s["id"], 16) < hi]) for name, lo, hi in PARTS]
    mini = [s for s in segs if MINI[0] <= int(s["id"], 16) < MINI[1]]
    cur, size = [], 0
    for s in mini:                                   # parts of about MINI[2] * 1000 bytes of text
        cur.append(s)
        size += len(line(s).encode("utf-8"))
        if size >= MINI[2] * 1000 or s is mini[-1]:
            parts.append((f"mini{len([p for p in parts if p[0].startswith('mini')]) + 1:02d}", cur))
            cur, size = [], 0
    for name, ss in parts:
        (OUT / f"{name}.txt").write_text("".join(line(s) for s in ss), encoding="utf-8")
    g = json.loads((ROOT / "script" / "gamble" / "gamble.json").read_text(encoding="utf-8"))["scenes"]
    (OUT / "gamble.txt").write_text("".join(f">> {s['id']} | JP: {s['jp']}\n   EN: {s['en']}\n".replace("\n\n", "\n")
                                            for s in g), encoding="utf-8")
    print(f"storyparts: {len(parts) + 1} parts -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
