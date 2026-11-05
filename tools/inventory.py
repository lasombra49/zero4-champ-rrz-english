"""RR-Z text inventory: the global message table, its segments and the text regions they fill.

    python -X utf8 tools/inventory.py      # summary

- Table $CF:4A41 (file 0x0F4A41): 4510 entries `lo hi bank`; entries pointing at 0xFF padding are unused.
- A segment starts at every pointer target (and at each orphan message) and runs to the next target or the
  message end ({end}), so pages that fall through into the next entry survive re-packing (as in RR).
- Regions: maximal runs of contiguous segments; their bytes are what the build may rewrite.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from tbl import Table  # noqa: E402

ROM_PATH = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
ROM = ROM_PATH.read_bytes()
JP = Table.load(ROOT / "tbl" / "jp.tbl")
TABLE, COUNT = 0x0F4A41, 4510
# Messages no table entry reaches (found by tools/re/textscan.py). Kept so the build can re-pack their regions;
# translating them is optional.
ORPHANS = [0x0C97BE, 0x0CD378]
# Other pointer tables into the text (whole-ROM scan for 24-bit pointers to segment starts, 2026-11-05: the only
# run of them outside the main table). (file offset, entries): car-picker prompts, read by $D0:C326 / C4C0 /
# C5E2 with index $A0; entry 0 is null. The build rewrites them with the main table.
EXTRA = [(0x0C06D2, 7)]
# 16-bit pointer table at $CC:0000-$06D1 (873 entries, bank $CC implied: code reads it with LDA $CC:xxxx,x and
# sets the bank to $CC itself, e.g. $E1:3098 enemy names). Sub-tables found 2026-11-05 by the RPG survey:
# $CC:0000 battle commands, $0006 spells, $0100 items (also the main game's item menu), $0300 item
# descriptions, $0500 enemies, $0600 a padded table, $06B2 car descriptions. Their targets must stay in bank
# $CC: the build packs them there (from NEAR_SPACE) and rewrites these entries.
NEAR = (0x0C0000, 873)
NEAR_SPACE = (0x0C06E7, 0x0CEF86)     # the bank-$CC text regions (freed by relocation)


def near_entries():
    """[(file offset of the 16-bit pointer, target file offset)] for the bank-$CC table."""
    base, n = NEAR
    return [(base + 2 * k, 0x0C0000 | int.from_bytes(ROM[base + 2 * k:base + 2 * k + 2], "little"))
            for k in range(n)]


def extra_entries():
    """[(file offset of the pointer, target file offset)] for the EXTRA tables (null entries skipped)."""
    out = []
    for base, n in EXTRA:
        for k in range(n):
            i = base + 3 * k
            p = int.from_bytes(ROM[i:i + 3], "little")
            if p:
                out.append((i, (p >> 16 & 0x3F) << 16 | (p & 0xFFFF)))
    return out


def entry(k):
    i = TABLE + 3 * k
    return (ROM[i + 2] & 0x3F) << 16 | int.from_bytes(ROM[i:i + 2], "little")


def build():
    """Returns (entries, segments). entries[k] = file offset or None (unused). segments: list of dicts
    {start, end, idx: [table indices], orphan}, sorted, non-overlapping."""
    entries = [entry(k) if ROM[entry(k)] != 0xFF else None for k in range(COUNT)]
    targets = {}
    for k, e in enumerate(entries):
        if e is not None:
            targets.setdefault(e, []).append(k)
    for o in ORPHANS:
        targets.setdefault(o, [])
    starts = sorted(targets)
    ends = {s: s + JP.decode(ROM, s, maxlen=4000)[1] for s in starts}
    segs = []
    for n, s in enumerate(starts):
        nxt = starts[n + 1] if n + 1 < len(starts) else len(ROM)
        segs.append({"start": s, "end": min(ends[s], nxt), "idx": targets[s], "orphan": not targets[s]})
    return entries, segs


def regions(segs):
    out = []
    for s in segs:
        if out and s["start"] <= out[-1][1]:
            out[-1][1] = max(out[-1][1], s["end"])
        else:
            out.append([s["start"], s["end"]])
    return out


if __name__ == "__main__":
    entries, segs = build()
    regs = regions(segs)
    print(f"entries {COUNT} (unused {entries.count(None)}), segments {len(segs)}, regions {len(regs)}, "
          f"bytes {sum(e - s for s, e in regs)}")
    for s, e in regs:
        print(f"  {s:06X}-{e:06X}  ${0xC0 + (s >> 16):02X}:{s & 0xFFFF:04X}  {e - s} bytes")
