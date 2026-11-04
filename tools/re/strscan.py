"""Scan for runs that decode as text ending in {end} (00 00): per-bank byte totals, and the runs themselves.
  python tools/re/strscan.py [--min 12] [--list BANK]"""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
rom = (ROOT / "rom" / "Zero 4 Champ RR (Japan) (Rev 1).sfc").read_bytes()
MIN = int(sys.argv[sys.argv.index("--min") + 1]) if "--min" in sys.argv else 12
LIST = int(sys.argv[sys.argv.index("--list") + 1], 16) if "--list" in sys.argv else None
KANJI_MAX = 0x475


def valid_from(o, limit=2000):
    """Parse forward; return end offset (after 00 00) if a clean message, else None. Also kana count."""
    i, kana, chars = o, 0, 0
    while i < len(rom) - 1 and i - o < limit:
        b = rom[i]
        if b == 0:
            if rom[i + 1] == 0:
                return i + 2, kana, chars
            i += 1
            continue
        if 1 <= b <= 4:
            g = b << 8 | rom[i + 1]
            if g > KANJI_MAX:
                return None
            i += 2
            chars += 1
            kana += 1
            continue
        if b in (5, 6, 7):
            i += 1
            continue
        if 0x09 <= b <= 0x58 or 0x59 <= b <= 0xA9:
            kana += 1
        chars += 1
        i += 1
    return None


def main():
    per = Counter()
    o = 0
    hits = []
    while o < len(rom) - 2:
        r = valid_from(o)
        if r and r[2] >= MIN and r[1] / max(r[2], 1) > 0.6:
            hits.append((o, r[0]))
            per[o >> 15] += r[0] - o
            o = r[0]
        else:
            o += 1
    for b in sorted(per):
        print(f"bank ${b:02X} {per[b]:6d}")
    print("total", sum(per.values()), "strings", len(hits))
    if LIST is not None:
        sys.path.insert(0, str(ROOT / "tools"))
        from tbl import Table
        t = Table.load(ROOT / "tbl" / "jp.tbl")
        for a, b in hits:
            if a >> 15 == LIST:
                print(f"{a:06X}", t.decode(rom, a, b - a)[0][:120])


if __name__ == "__main__":
    main()
