"""Dump the script: one JSON file per message table into script/ (never overwrites English).

    python tools/extract.py            # writes missing files only
    python tools/extract.py --force    # rewrite jp fields from the ROM, keeping en/notes/status per id

Segment fields: id (file offset of its first byte, hex), jp, en, list (menu-list item, ends at the next item),
max (byte length of the original, for reference), notes, status. Tokens: {br} line break, {end} page end,
{eom} message end, {c05}/{c06} substring splice, {c07} marker, {sp2} narrow space."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import inventory  # noqa: E402
from tbl import Table  # noqa: E402

JP = Table.load(ROOT / "tbl" / "jp.tbl")


def table_name(t):
    return f"{t['table']:06X}"


def segments_by_table():
    tables, targets, segs = inventory.build()
    own = {}
    for t in tables:
        bank = t["table"] & ~0x7FFF
        for _, p in t["ptrs"]:
            own.setdefault(bank | (p & 0x7FFF), table_name(t))
    out = {table_name(t): {"table": table_name(t), "kind": t["kind"], "segments": []} for t in tables}
    for o in sorted(segs):
        s = segs[o]
        text, n = JP.decode(inventory.ROM, s["start"], s["end"] - s["start"])
        assert n == s["end"] - s["start"]
        out[own[o]]["segments"].append({"id": f"{o:06X}", "jp": text, "en": "", "list": s["list"],
                                         "max": n, "notes": "", "status": "new"})
    return tables, out


def main():
    force = "--force" in sys.argv
    _, out = segments_by_table()
    d = ROOT / "script"
    d.mkdir(exist_ok=True)
    wrote = kept = 0
    for name, data in out.items():
        path = d / f"{name}.json"
        if path.exists():
            if not force:
                kept += 1
                continue
            old = {s["id"]: s for s in json.loads(path.read_text(encoding="utf-8"))["segments"]}
            for s in data["segments"]:
                o = old.get(s["id"])
                if o:
                    if o["jp"] != s["jp"] and o.get("en"):
                        s["status"] = "jp-changed"
                    else:
                        s["status"] = o.get("status", s["status"])
                    s["en"], s["notes"] = o.get("en", ""), o.get("notes", "")
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        wrote += 1
    print(f"script/: wrote {wrote}, kept {kept} (use --force to refresh jp)")


if __name__ == "__main__":
    main()
