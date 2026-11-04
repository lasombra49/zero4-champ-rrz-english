"""Name the strings that tools/lua/overflow.lua saw clipped in game.

    python -X utf8 tools/overflow.py work/qa/RUN/log.txt [more logs]

Each OVERFLOW line has the text pointer (CPU address, the byte after the clipped glyph) and the field width in
px; build/segs.json (written by build.py) maps it to the segment holding it. Prints id, field px, the px the
text needs (tools/textfit.py), and the English, so a fix can go into tools/fix.py or tools/windows.json."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


def file_off(cpu):
    return ((cpu >> 16) & 0x7F) * 0x8000 + (cpu & 0x7FFF)


def main(paths):
    import textfit
    segmap = json.loads((ROOT / "build" / "segs.json").read_text())
    spans = sorted((o, o + n, i) for i, (o, n) in segmap.items())
    text = {}
    for f in (ROOT / "script").glob("*.json"):
        for s in json.loads(f.read_text(encoding="utf-8"))["segments"]:
            text[s["id"]] = s
    seen = set()
    for p in paths:
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            m = re.search(r"OVERFLOW f(\d+) ptr=([0-9A-F]{6}) field=(\d+) px_end=(\d+)", line)
            if not m:
                continue
            off = file_off(int(m.group(2), 16)) - 1
            hit = next((i for a, b, i in spans if a <= off < b), None)
            if hit is None:
                print(f"f{m.group(1)} ptr {m.group(2)}: not in a script segment (RAM or code-built text)")
                continue
            if hit in seen:
                continue
            seen.add(hit)
            en = text[hit]["en"] or text[hit]["jp"]
            try:
                need = max(textfit.text_w(part) for part in re.split(r"\{br\}|\{end\}|\{eom\}|\{p\}", en) if part)
            except Exception:
                need = "?"
            print(f"{hit}  field {m.group(3)} px  needs {need} px  (clip seen at {m.group(4)})  {en!r}")


if __name__ == "__main__":
    main(sys.argv[1:])
