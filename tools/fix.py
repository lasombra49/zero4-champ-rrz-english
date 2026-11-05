"""Put English into script/*.json: python3 -X utf8 tools/fix.py FILE.tsv [--check]

Lines `id<TAB>English` (# comments, blank lines skipped). English uses the script's control codes: {br} new
line, {next} wait + new page, {hero} the hero's name, and must end with the Japanese segment's own trailing
codes (e.g. {next}{end}); {hero}/{num}/{sub58}... splices must match the Japanese in order. Checked per line
against the segment's measured box (tools/boxes.py: px per line, lines per page) with the English font's
advances (build/vwf_tables.asm, tools/mkfont.py). Nothing is written if any line fails; --check writes nothing.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import boxes  # noqa: E402

SPLICE = re.compile(r"\{(?:hero|num|num32|snum|sub58|subtab)\}")
TAIL = re.compile(r"(?:\{[a-z0-9]+\})+$")
HERO_PX = 6 * 7          # name entry allows 6 characters: budget a wide name


def advances():
    import build
    tab = build.en_table()          # regenerates the font tables
    t = (ROOT / "build" / "vwf_tables.asm").read_text().split("vwf_adv:")[1]
    adv = [int(x, 16) for x in re.findall(r"\$([0-9A-Fa-f]{2})", t)]
    return tab, adv


def width(line, tab, adv):
    px = 0
    for part in re.split(r"(\{[a-z0-9]+\})", line):
        if not part:
            continue
        if part == "{hero}":
            px += HERO_PX
        elif part.startswith("{"):
            continue
        else:
            for b in tab.encode(part):
                px += adv[b] if b >= 7 else 0
    return px


def check(sid, jp, en, tab, adv):
    errs = []
    if SPLICE.findall(jp) != SPLICE.findall(en):
        errs.append(f"splices {SPLICE.findall(jp)} != {SPLICE.findall(en)}")
    jt, et = TAIL.search(jp), TAIL.search(en)
    jt, et = jt.group(0) if jt else "", et.group(0) if et else ""
    if not et.endswith(jt[-12:] if jt.endswith("{next}{end}") else jt) and jt:
        errs.append(f"ending {et!r} should end like the Japanese {jt!r}")
    try:
        tab.encode(re.sub(r"\{[a-z0-9]+\}", "", en))
    except Exception as e:  # noqa: BLE001
        errs.append(f"not encodable: {e}")
        return errs
    lim = boxes.limits(sid)
    if lim:
        name, px, lines = lim
        body = TAIL.sub("", en)
        for page in body.split("{next}"):
            ls = page.split("{br}")
            if len(ls) > lines:
                errs.append(f"{len(ls)} lines on a page ({name}: {lines})")
            for ln in ls:
                w = width(ln, tab, adv)
                if w > px:
                    errs.append(f"{w} px > {px} ({name}): {ln!r}")
    return errs


def main(path, write=True):
    files = {}
    for f in sorted((ROOT / "script").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for s in d["segments"]:
            files[s["id"]] = (f, d, s)
    tab, adv = advances()
    bad, todo = 0, []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        sid, _, en = line.partition("\t")
        sid = sid.strip()
        if sid not in files:
            print(f"line {n}: unknown id {sid}"); bad += 1; continue
        errs = check(sid, files[sid][2]["jp"], en, tab, adv)
        for e in errs:
            print(f"{sid}: {e}")
        bad += bool(errs)
        todo.append((sid, en))
    if bad:
        sys.exit(f"{bad} segment(s) failed; nothing written")
    if write:
        touched = set()
        for sid, en in todo:
            f, d, s = files[sid]
            s["en"], s["status"] = en, "translated"
            touched.add(f)
        for f in touched:
            d = files[next(i for i in files if files[i][0] == f)][1]
            f.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(todo)} segment(s) {'written' if write else 'ok'}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], write="--check" not in sys.argv)
