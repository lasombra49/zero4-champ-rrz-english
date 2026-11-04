"""Find text-like regions: windows where hiragana/katakana bytes and kanji prefixes dominate.
  python tools/re/textscan.py [WINDOW]"""
import sys
from pathlib import Path

rom = (Path(__file__).resolve().parents[2] / "rom" / "Zero 4 Champ RR (Japan) (Rev 1).sfc").read_bytes()
W = int(sys.argv[1]) if len(sys.argv) > 1 else 256


def score(b):
    kana = sum(1 for x in b if 0x09 <= x <= 0x58)
    kanji = sum(1 for i in range(len(b) - 1) if 1 <= b[i] <= 4)
    zero = b.count(0)
    ff = b.count(0xFF)
    return (kana + 2 * kanji) / len(b), zero / len(b), ff / len(b)


runs = []
cur = None
for o in range(0, len(rom), W):
    s, z, f = score(rom[o:o + W])
    hit = s > 0.45 and z < 0.3 and f < 0.2
    if hit and cur is None:
        cur = [o, o + W]
    elif hit:
        cur[1] = o + W
    elif cur:
        runs.append(cur)
        cur = None
if cur:
    runs.append(cur)
tot = 0
for a, b in runs:
    tot += b - a
    print(f"{a:06X}-{b:06X}  {b - a:6d}  ${(a >> 15):02X}:{0x8000 | (a & 0x7FFF):04X}")
print("total", tot)
