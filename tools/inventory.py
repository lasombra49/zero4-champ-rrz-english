"""Text inventory for Zero4 Champ RR -> work/re/inventory.json (see docs/re/text.md).

Sources of pointers (all 16-bit, bank = the table's bank):
  direct  - code loads a message table into $3F-$41 (LDA #lo STA $3F / #hi $40 / #bank $41). One level.
  scene   - scene setup stores a group table in $61-$63. Event opcode 28 <g> selects [$61+2g] as the message base;
            message opcodes index from there. All sub-tables of one scene form one continuous pointer list, so the
            list runs from the first sub-table to the lowest string address.
  event   - event opcode 2C <lo hi bank> <n> (only $01:9258 is real).
Text: 00 = line break, 00 00 = page end, 00 00 00 = message end. A message's later pages have no pointer.
Segments: every pointer target starts a segment; a segment runs to the next target or to the end of the text run.
  python tools/inventory.py [--uncovered]"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tbl import Table  # noqa: E402

ROM = (ROOT / "rom" / "Zero 4 Champ RR (Japan) (Rev 1).sfc").read_bytes()
T = Table.load(ROOT / "tbl" / "jp.tbl")
KANJI_MAX = 0x475


def off(bank, addr):
    return ((bank & 0x7F) << 15) | (addr & 0x7FFF)


def w(o):
    return ROM[o] | ROM[o + 1] << 8


def ptr_run(start, stop_at=None):
    """Pointer words from `start` until the lowest pointed-to address (or stop_at)."""
    out, i, first = [], start, 0x10000
    while True:
        a = 0x8000 | (i & 0x7FFF)
        if a >= first or (stop_at is not None and i >= stop_at):
            break
        p = w(i)
        if p < 0x8000:
            break
        out.append((i, p))
        first = min(first, p)
        i += 2
    return out


def direct_tables():
    found = {}
    for m in re.finditer(rb"\xa9(.)\x85\x3f\xa9(.)\x85\x40\xa9(.)\x85\x41", ROM, re.S):
        bank, hi, lo = m[3][0], m[2][0], m[1][0]
        if bank < 0x40 and hi & 0x80:
            found.setdefault(off(bank, hi << 8 | lo), []).append({"at": m.start(), "lo": m.start() + 1,
                                                                   "hi": m.start() + 5, "bank": m.start() + 9})
    # event 2C <lo hi bank> <n>: only these two tables are real (others are byte noise); n=0 means runtime index
    for pat, tab in ((rb"\x2c\x58\x92\x01", 0x009258), (rb"\x2c\x2d\x8a\x03", 0x018A2D)):
        for m in re.finditer(pat, ROM):
            found.setdefault(tab, []).append({"at": m.start(), "lo": m.start() + 1, "hi": m.start() + 2,
                                              "bank": m.start() + 3})
    # {c05} callbacks: LDA tab,x STA $48 / LDA tab+1,x STA $49 / LDA #bank STA $4A (substring tables)
    for m in re.finditer(rb"\xbf(.)(.)(.)\x85\x48\xbf(.)(.)(.)\x85\x49\xa9(.)\x85\x4a", ROM, re.S):
        lo, hi, bank = m[1][0], m[2][0], m[3][0]
        if bank < 0x40 and hi & 0x80 and m[7][0] == bank:
            found.setdefault(off(bank, hi << 8 | lo), []).append(
                {"at": m.start(), "lo": m.start() + 1, "hi": m.start() + 2, "bank": m.start() + 3,
                 "lo2": m.start() + 7, "hi2": m.start() + 8, "bank2": m.start() + 9, "bank3": m.start() + 13})
    # Same shape into any DP triple: LDA tab,x STA d / LDA tab+1,x STA d+1 / LDA #bank STA d+2. The name-entry
    # keyboard ($01:9816, $01:9847, $01:99BA) reads the 009A9D row strings this way to find the picked character.
    # Only attached to tables already found above, so it cannot invent a table.
    for m in re.finditer(rb"\xbf(.)(.)(.)\x85(.)\xbf(.)(.)(.)\x85(.)\xa9(.)\x85(.)", ROM, re.S):
        lo, hi, bank, d = m[1][0], m[2][0], m[3][0], m[4][0]
        if d == 0x48 or not (m[8][0] == d + 1 and m[10][0] == d + 2 and m[9][0] == bank):
            continue
        if (m[5][0], m[6][0], m[7][0]) != ((lo + 1) & 0xFF, hi + (lo == 0xFF), bank) or not hi & 0x80:
            continue
        tab = off(bank, hi << 8 | lo)
        if tab in found and not any(r["at"] == m.start() for r in found[tab]):
            found[tab].append({"at": m.start(), "lo": m.start() + 1, "hi": m.start() + 2, "bank": m.start() + 3,
                               "lo2": m.start() + 7, "hi2": m.start() + 8, "bank2": m.start() + 9,
                               "bank3": m.start() + 13})
    return found


def scene_tables():
    found = {}
    for m in re.finditer(rb"\xa9(.)\x85\x61\xa9(.)\x85\x62\xa9(.)\x85\x63", ROM, re.S):
        bank, hi, lo = m[3][0], m[2][0], m[1][0]
        if bank < 0x40 and hi & 0x80:
            found.setdefault(off(bank, hi << 8 | lo), []).append({"at": m.start(), "lo": m.start() + 1,
                                                                   "hi": m.start() + 5, "bank": m.start() + 9})
    return found


def tok_len(o):
    """Length of one text token at o, or None if not text. 00 handled by caller."""
    b = ROM[o]
    if 1 <= b <= 4:
        return 2 if (b << 8 | ROM[o + 1]) <= KANJI_MAX else None
    return 1


def page_end(o, limit=1500):
    """Parse one page from o; return offset just past its 00 00, or None."""
    i = o
    while i - o < limit:
        if ROM[i] == 0:
            if ROM[i + 1] == 0:
                return i + 2
            i += 1
            continue
        n = tok_len(i)
        if n is None:
            return None
        i += n
    return None


def segment_end(o, targets, list_mode, strict=False):
    """End of the segment starting at o."""
    if list_mode:  # menu list item: one line, through its 00 (a list's last item is followed by code/data)
        i = o
        while True:
            if i != o and i in targets:
                return i
            if ROM[i] == 0:  # keep a list terminator (00 00 / 00 00 00) that follows the last item
                j = i + 1
                while j < i + 3 and ROM[j] == 0 and j not in targets:
                    j += 1
                return j
            n = tok_len(i)
            if n is None:
                return i
            i += n
    e = page_end(o)
    if e is None:
        return None
    while True:
        if ROM[e] == 0:            # 00 00 00: message end
            return e + 1
        if e in targets:
            return e
        nxt = page_end(e)
        if nxt is None:
            return e
        if any(t in targets for t in range(e + 1, nxt)):  # a "page" that runs over another string: not ours
            return e
        body = ROM[e:nxt - 2]
        # menu/description tables: a following "page" with little hiragana is code or data, not a page
        if strict and (not body or sum(1 for b in body if 0x09 <= b <= 0x58) / len(body) < 0.3):
            return e
        e = nxt


def build():
    tables = []
    for tab, src in sorted(direct_tables().items()):
        ptrs = ptr_run(tab)
        tables.append({"kind": "direct", "table": tab, "src": src, "ptrs": [[a, p] for a, p in ptrs]})
    for tab, src in sorted(scene_tables().items()):
        groups = ptr_run(tab)
        first_sub = min(((tab & ~0x7FFF) | (p & 0x7FFF)) for _, p in groups)
        ptrs = ptr_run(first_sub)
        tables.append({"kind": "scene", "table": tab, "src": src, "groups": [[a, p] for a, p in groups],
                       "list": first_sub, "ptrs": [[a, p] for a, p in ptrs]})
    # targets and segments
    targets = {}
    for t in tables:
        bank = t["table"] & ~0x7FFF
        for a, p in t["ptrs"]:
            targets.setdefault(bank | (p & 0x7FFF), []).append(a)
    tset = set(targets)
    segs = {}
    for t in tables:
        bank = t["table"] & ~0x7FFF
        first = min(bank | (p & 0x7FFF) for _, p in t["ptrs"]) if t["ptrs"] else None
        # a direct table whose strings hold no 00 00 before the next target is a menu list
        for a, p in t["ptrs"]:
            o = bank | (p & 0x7FFF)
            if o in segs:
                continue
            e = page_end(o)
            nxt = min((x for x in tset if x > o), default=None)
            list_mode = e is None or (nxt is not None and e > nxt)
            segs[o] = {"start": o, "end": segment_end(o, tset, list_mode, strict=t["kind"] != "scene"),
                       "list": list_mode}
        # a list's last item has no next pointer to stop it: if most of the table is list items, all of it is
        mine = sorted({bank | (p & 0x7FFF) for _, p in t["ptrs"]})
        if t["kind"] != "scene" and sum(segs[o]["list"] for o in mine) * 2 > len(mine):
            for o in mine:
                if not segs[o]["list"]:
                    segs[o] = {"start": o, "end": segment_end(o, tset, True), "list": True}
    return tables, targets, segs


def main():
    tables, targets, segs = build()
    bad = [s for s in segs.values() if s["end"] is None]
    nbytes = sum(s["end"] - s["start"] for s in segs.values() if s["end"])
    print(f"tables: {sum(t['kind'] == 'direct' for t in tables)} direct, {sum(t['kind'] == 'scene' for t in tables)} "
          f"scene; segments {len(segs)} ({len(bad)} bad, {sum(s['list'] for s in segs.values())} list items); "
          f"text bytes {nbytes}")
    for s in bad[:10]:
        print(f"  bad segment at {s['start']:06X}")
    out = {"tables": tables, "segments": sorted(segs.values(), key=lambda s: s["start"]),
           "targets": {f"{k:06X}": v for k, v in sorted(targets.items())}}
    (ROOT / "work" / "re").mkdir(parents=True, exist_ok=True)
    (ROOT / "work" / "re" / "inventory.json").write_text(json.dumps(out, indent=1))
    if "--uncovered" in sys.argv:
        covered = set()
        for s in segs.values():
            if s["end"]:
                covered.update(range(s["start"], s["end"]))
        uncovered(covered)


def uncovered(covered):
    hira = set(range(0x09, 0x59))
    hits = []
    for m in re.finditer(rb"\x00\x00", ROM):
        e = m.end()
        if e - 1 in covered:
            continue
        s = e - 2
        while s > 0 and e - s < 300 and not (ROM[s - 1] == 0 and ROM[s - 2] == 0) and s - 1 not in covered:
            s -= 1
        seg = ROM[s:e - 2]
        if len(seg) < 8:
            continue
        if sum(1 for b in seg if b in hira) / len(seg) > 0.55 and page_end(s) == e:
            hits.append((s, e))
    tot = 0
    for s, e in hits:
        tot += e - s
        print(f"  uncovered {s:06X}-{e:06X}: {T.decode(ROM, s, e - s)[0][:70]}")
    print("uncovered runs", len(hits), "bytes", tot)


if __name__ == "__main__":
    main()
