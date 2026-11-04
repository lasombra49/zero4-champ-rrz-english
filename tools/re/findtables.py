"""Inventory message tables: (a) code that loads $3F/$40/$41 with immediates, (b) event-script commands
2C/2E/.. <lo hi bank> <msg> that point at a table. A table is kept only if the referenced message decodes
cleanly (known codes only, ends in {end}). Prints table offset, sources, max msg index referenced.
  python tools/re/findtables.py [--json work/re/tables.json]"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from tbl import Table  # noqa: E402

rom = (ROOT / "rom" / "Zero 4 Champ RR (Japan) (Rev 1).sfc").read_bytes()
t = Table.load(ROOT / "tbl" / "jp.tbl")


def off(bank, addr):
    return ((bank & 0x7F) << 15) | (addr & 0x7FFF)


def msg_ok(o):
    try:
        s, n = t.decode(rom, o, maxlen=1200)
    except Exception:
        return False
    if not s.endswith("{end}") or "[" in s:
        return False
    return n >= 3


def table_ok(tab, idx):
    """idx is 1-based message number."""
    i = tab + 2 * (idx - 1)
    if i + 2 > len(rom):
        return False
    p = rom[i] | rom[i + 1] << 8
    if p < 0x8000:
        return False
    return msg_ok((tab & ~0x7FFF) | (p & 0x7FFF))


tables = defaultdict(lambda: {"src": set(), "idx": set()})
for m in re.finditer(rb"\xa9(.)\x85\x3f\xa9(.)\x85\x40\xa9(.)\x85\x41", rom, re.S):
    tab = off(m[3][0], m[2][0] << 8 | m[1][0])
    if m[3][0] < 0x40 and (m[2][0] & 0x80):
        tables[tab]["src"].add(f"code@{m.start():06X}")
for o in range(len(rom) - 5):
    op = rom[o]
    if op not in (0x2C, 0x2E):
        continue
    lo, hi, bank, idx = rom[o + 1], rom[o + 2], rom[o + 3], rom[o + 4]
    if not (hi & 0x80) or bank >= 0x40 or idx == 0:
        continue
    tab = off(bank, hi << 8 | lo)
    if table_ok(tab, idx):
        tables[tab]["src"].add(f"ev{op:02X}@{o:06X}")
        tables[tab]["idx"].add(idx)

out = []
for tab in sorted(tables):
    v = tables[tab]
    out.append({"table": tab, "bank": tab >> 15, "src": sorted(v["src"]), "idx": sorted(v["idx"])})
    ev = [s for s in v["src"] if s.startswith("ev")]
    print(f"{tab:06X} ${tab >> 15:02X}:{0x8000 | tab & 0x7FFF:04X} code={len(v['src']) - len(ev)} ev={len(ev)} "
          f"maxidx={max(v['idx'], default=0)}")
if "--json" in sys.argv:
    Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1))
print(len(out), "tables")
