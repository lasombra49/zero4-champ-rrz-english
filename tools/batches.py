"""Translation batches (skill: references/translation.md).

    python3 -X utf8 tools/batches.py split [--size 60]   -> work/tl/batches.json (story order, untranslated only)
    python3 -X utf8 tools/batches.py export NAME         -> work/tl/NAME.src.tsv (id, box, Japanese) and
                                                            work/tl/NAME.terms.md (glossary rows it uses)
    python3 -X utf8 tools/batches.py merge NAME          work/tl/NAME.tsv (id<TAB>English) -> script, via tools/fix.py
    python3 -X utf8 tools/batches.py status              per region: translated / total

Order: main story ($CD:F756-$CF:4A41, address order = story order within a scene), then the RPG ($CC and below),
then the mini stories ($CD:0000-$CD:F755). Batch names: main01.., rpg01.., mini01... A batch never splits a run of
segments closer than 0x200 bytes when it can help it (one scene stays together).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TL = ROOT / "work" / "tl"
sys.path.insert(0, str(ROOT / "tools"))
import boxes  # noqa: E402

REGIONS = [("main", 0x0DF756, 0x100000), ("rpg", 0x000000, 0x0D0000), ("mini", 0x0D0000, 0x0DF756)]


def segments():
    out = []
    for f in sorted((ROOT / "script").glob("*.json")):
        out += json.loads(f.read_text(encoding="utf-8"))["segments"]
    return sorted(out, key=lambda s: int(s["id"], 16))


def split(size):
    plan = {}
    segs = segments()
    for name, lo, hi in REGIONS:
        todo = [s for s in segs if lo <= int(s["id"], 16) < hi and not s["en"]]
        n, cur, prev = 1, [], None
        for s in todo:
            a = int(s["id"], 16)
            if len(cur) >= size and (prev is None or a - prev > 0x200 or len(cur) >= size * 1.5):
                plan[f"{name}{n:02d}"] = cur; n += 1; cur = []
            cur.append(s["id"]); prev = a
        if cur:
            plan[f"{name}{n:02d}"] = cur
    TL.mkdir(parents=True, exist_ok=True)
    (TL / "batches.json").write_text(json.dumps(plan, indent=1) + "\n")
    print(f"{len(plan)} batches, {sum(len(v) for v in plan.values())} segments -> {TL / 'batches.json'}")


def glossary_rows():
    rows = []
    for line in (ROOT / "glossary.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("|") and not line.startswith("|---") and not line.startswith("| JP"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if cells and cells[0]:
                rows.append((cells[0], line))
    return rows


def choice_x(jp):
    """Pixel x of each label in the Japanese choice lines ({nowait}{col..} lines laid out with spaces):
    full-width space / kana 8 px, kanji 12 px. Returned as '{x:40}行く {x:92}行かない' hints."""
    sys.path.insert(0, str(ROOT / "tools"))
    from tbl import Table
    tab = Table.load(ROOT / "tbl" / "jp.tbl")
    out = []
    for line in jp.split("{br}"):
        if "{nowait}" not in line and "{col" not in line:
            continue
        body = re.sub(r"\{[A-Za-z0-9]+\}", "", line)
        x, labels, cur, start = 0, [], "", None
        for ch in body:
            if ch == "　":
                if cur:
                    labels.append(f"{{x:{start}}}{cur}"); cur = ""
                x += 8
                continue
            if not cur:
                start = x
            cur += ch
            x += 12 if len(tab.encode(ch)) == 2 else 8
        if cur:
            labels.append(f"{{x:{start}}}{cur}")
        out.append(" ".join(labels))
    return " | ".join(out)


def export(name):
    plan = json.loads((TL / "batches.json").read_text())
    by = {s["id"]: s for s in segments()}
    ids = plan[name]
    lines = ["# id\tbox\tJapanese  (write work/tl/%s.tsv: id<TAB>English)" % name]
    jp_all = ""
    for i in ids:
        lim = boxes.limits(i)
        box = f"{lim[0]} {lim[1]}px x{lim[2]}" if lim else "rpg (unmeasured)"
        cx = choice_x(by[i]["jp"])
        lines.append(f"{i}\t{box}\t{by[i]['jp']}" + (f"\t[choices: {cx}]" if cx else ""))
        jp_all += by[i]["jp"]
    (TL / f"{name}.src.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    terms = []
    for jp, line in glossary_rows():
        keys = [k.strip() for k in re.split(r"/|・", jp) if k.strip() and not k.strip().startswith("{")]
        if any(re.sub(r"[()（）]", "", k) in jp_all for k in keys):
            terms.append(line)
    (TL / f"{name}.terms.md").write_text("| JP | EN | notes | Avoid |\n|---|---|---|---|\n" + "\n".join(terms) + "\n",
                                         encoding="utf-8")
    print(f"{name}: {len(ids)} segments, {len(terms)} glossary rows -> {TL / (name + '.src.tsv')}")


def merge(name):
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "fix.py"), str(TL / f"{name}.tsv")])
    sys.exit(r.returncode)


def status():
    segs = segments()
    for name, lo, hi in REGIONS:
        part = [s for s in segs if lo <= int(s["id"], 16) < hi]
        print(f"{name:5s} {sum(bool(s['en']) for s in part):5d} / {len(part)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "split":
        split(int(a[a.index("--size") + 1]) if "--size" in a else 60)
    elif a[0] == "export":
        export(a[1])
    elif a[0] == "merge":
        merge(a[1])
    else:
        status()
