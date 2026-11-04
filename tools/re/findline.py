"""Find a line seen on screen: hiragana encoded as RR code - 2, '?' = any one byte, '*' = any kanji pair (01-04 xx).

    python -X utf8 tools/re/findline.py "**でね???" [--shift -2]
Prints each hit's file offset and HiROM address with the surrounding bytes.
"""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
ap.add_argument("pattern")
ap.add_argument("--shift", type=int, default=-2)
ap.add_argument("--rr-tbl", default="/home/claude/zero4-champ-rr-english/tbl/jp.tbl")
a = ap.parse_args()
z = (ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc").read_bytes()
kana = {}
for line in open(a.rr_tbl, encoding="utf-8"):
    line = line.rstrip("\n")
    if "=" in line and not line.startswith("#"):
        h, ch = line.split("=", 1)
        if len(h) == 2 and len(ch) == 1 and 0x09 <= int(h, 16) <= 0x58:
            kana[ch] = int(h, 16) + a.shift
rx = b""
for ch in a.pattern:
    if ch == "?":
        rx += b"."
    elif ch == "*":
        rx += b"[\x01-\x04]."
    else:
        rx += re.escape(bytes([kana[ch]]))
for m in re.finditer(rx, z, re.S):
    o = m.start()
    print(f"{o:06X}  ${0xC0 + (o >> 16):02X}:{o & 0xFFFF:04X}  {z[o:o + 24].hex(' ')}")
