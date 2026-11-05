"""Dump the script into script/: one JSON file per 100 table entries (m0000.json ...), plus orphans.json.

    python -X utf8 tools/extract.py            # writes missing files only
    python -X utf8 tools/extract.py --force    # rewrite jp fields from the ROM, keeping en/notes/status per id

Segment fields: id (file offset of its first byte, hex), idx (table entries that point at it; empty = orphan),
jp, en, max (byte length of the original, for reference), notes, status. A segment is filed under its lowest
table index. Tokens: docs/re/text.md (control codes 00 xx as {br} {next} {end} ..., unread kanji {kNNN}).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import inventory  # noqa: E402

PER_FILE = 100


def file_of(seg):
    return "orphans" if seg["orphan"] else f"m{min(seg['idx']) // PER_FILE * PER_FILE:04d}"


def collect():
    _, segs = inventory.build()
    out = {}
    for s in segs:
        text, n = inventory.JP.decode(inventory.ROM, s["start"], s["end"] - s["start"])
        assert n == s["end"] - s["start"]
        name = file_of(s)
        out.setdefault(name, {"file": name, "segments": []})["segments"].append(
            {"id": f"{s['start']:06X}", "idx": s["idx"], "jp": text, "en": "", "max": n, "notes": "",
             "status": "unused" if s["orphan"] else "new"})
    for d in out.values():
        d["segments"].sort(key=lambda g: (min(g["idx"]) if g["idx"] else 0, g["id"]))
    return out


def main():
    force = "--force" in sys.argv
    out = collect()
    d = ROOT / "script"
    d.mkdir(exist_ok=True)
    wrote = kept = 0
    for name, data in sorted(out.items()):
        path = d / f"{name}.json"
        if path.exists():
            if not force:
                kept += 1
                continue
            old = {s["id"]: s for s in json.loads(path.read_text(encoding="utf-8"))["segments"]}
            for s in data["segments"]:
                o = old.get(s["id"])
                if o:
                    s["status"] = "jp-changed" if o["jp"] != s["jp"] and o.get("en") else o.get("status", s["status"])
                    s["en"], s["notes"] = o.get("en", ""), o.get("notes", "")
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        wrote += 1
    print(f"script/: wrote {wrote}, kept {kept} (use --force to refresh jp)")


if __name__ == "__main__":
    main()
