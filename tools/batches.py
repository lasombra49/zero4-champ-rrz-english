"""Translation batches.

    python tools/batches.py export TABLE [TABLE..]   -> work/tl/<TABLE>.tsv  (id, form, limit, jp); refuses to overwrite
    python tools/batches.py check  work/tl/<TABLE>.out.tsv   validate only (exit 1 on any error)
    python tools/batches.py merge  work/tl/<TABLE>.out.tsv   validate, then write en into script/<TABLE>.json

Output format: one line per id, `id<TAB>English`. English is authored text: `{br}` forces a line break, `{p}` a page
break, otherwise the build wraps to the box (tools/textfit.py). Don't type the terminator ({eom}/{end}/list {br}):
the build adds the original one. Keep every {c05}/{c06} splice (same count and order as the JP); {c07} keep count.
Checks: id set = table id set (subset allowed with --partial), splices, encodable with tbl/en.tbl, fit problems."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import textfit  # noqa: E402

TL = ROOT / "work" / "tl"


def load(table):
    p = ROOT / "script" / f"{table}.json"
    return p, json.loads(p.read_text(encoding="utf-8"))


def form(s, kind):
    if s["list"]:
        return "menu"
    return "dlg" if kind == "scene" else "text"


def export(tables):
    TL.mkdir(parents=True, exist_ok=True)
    for t in tables:
        out = TL / f"{t}.tsv"
        if out.exists():
            print(f"{out} exists; not overwritten")
            continue
        _, d = load(t)
        prof, _ = textfit.profile(t, d["kind"], d["segments"])
        lines = [f"# table {t} ({d['kind']}) box {prof['px']}px x {prof['lines']} lines; id\tform\tlimit\tjp"]
        for s in d["segments"]:
            lim = f"{textfit.jp_line_w(s['jp'][:-4] if s['jp'].endswith('{br}') else s['jp'])}px" if s["list"] \
                else f"{prof['px']}px"
            lines.append(f"{s['id']}\t{form(s, d['kind'])}\t{lim}\t{s['jp']}")
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"{out}: {len(d['segments'])} entries")


def splices(s, which=("c05", "c06")):
    return [m for m in re.findall(r"\{(c0[567])\}", s) if m in which]


def check(path, partial=False):
    table = Path(path).name.split(".")[0]
    jpath, d = load(table)
    segs = {s["id"]: s for s in d["segments"]}
    prof, _ = textfit.profile(table, d["kind"], d["segments"])
    got, errs = {}, []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        if "\t" not in line:
            errs.append(f"line {n}: no tab")
            continue
        i, en = line.split("\t", 1)
        i = i.strip()
        en = en.strip()
        if i in got:
            errs.append(f"{i}: duplicate")
        got[i] = en
    missing = set(segs) - set(got)
    extra = set(got) - set(segs)
    if extra:
        errs.append(f"unknown ids: {sorted(extra)[:10]}")
    if missing and not partial:
        errs.append(f"missing ids: {sorted(missing)[:10]} (+{max(0, len(missing) - 10)})")
    for i, en in got.items():
        s = segs.get(i)
        if not s:
            continue
        if re.search(r"\{(eom|end)\}", en):
            errs.append(f"{i}: don't type terminators ({{eom}}/{{end}}); use {{p}} for a page break")
        if splices(en) != splices(s["jp"]):
            errs.append(f"{i}: splices {splices(en)} != JP {splices(s['jp'])}")
        if en.count("{c07}") != s["jp"].count("{c07}"):
            errs.append(f"{i}: {{c07}} count differs from JP")
        if re.search(r"[^\x20-\x7e]", en):
            errs.append(f"{i}: non-ASCII character in {en!r}")
        seg = dict(s, en=en)
        try:
            text, probs = textfit.fit_segment(seg, prof)
            textfit.table().encode(text.replace("{p}", ""))
        except ValueError as e:
            errs.append(f"{i}: {e}")
            continue
        for p in probs:
            errs.append(f"{i}: {p}")
    return table, jpath, d, got, errs


def main():
    a = sys.argv[1:]
    cmd = a[0]
    if cmd == "export":
        export(a[1:])
        return
    partial = "--partial" in a
    path = [x for x in a[1:] if not x.startswith("--")][0]
    table, jpath, d, got, errs = check(path, partial)
    for e in errs:
        print("ERROR", e)
    if errs:
        print(f"{len(errs)} errors")
        sys.exit(1)
    print(f"OK {table}: {len(got)} entries")
    if cmd == "merge":
        for s in d["segments"]:
            if s["id"] in got:
                s["en"] = got[s["id"]]
                s["status"] = "translated"
        jpath.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"merged into {jpath.name}")


if __name__ == "__main__":
    main()
