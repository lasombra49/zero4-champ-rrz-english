"""First-look comparison of RR-Z against RR: font, renderer code, text encoded with RR's table."""
import re
import sys

rr = open("/home/claude/zero4-champ-rr-english/rom/Zero 4 Champ RR (Japan) (Rev 1).sfc", "rb").read()
z = open("/home/claude/zero4-champ-rrz-english/rom/Zero 4 Champ RR-Z (Japan).sfc", "rb").read()


def hirom(off):
    return f"${0xC0 + (off >> 16):02X}:{off & 0xFFFF:04X}"


# 1. font: RR glyph g at 0x58000 + g*32 (g < 0x400), else 0x178000
def glyph(g):
    return rr[0x58000 + g * 32:0x58000 + g * 32 + 32] if g < 0x400 else rr[0x178000 + (g - 0x400) * 32:][:32]

hits = {}
for g in list(range(0x09, 0x60)) + list(range(0x100, 0x140)):
    gl = glyph(g)
    if gl.count(0) > 28:
        continue
    for m in re.finditer(re.escape(gl), z):
        hits.setdefault(g, []).append(m.start())
print("font glyphs found:", len(hits), "of tested; sample:")
for g in list(hits)[:8]:
    print(f"  glyph {g:03X} at", [hex(o) for o in hits[g][:3]])
offs = [hits[g][0] - g * 32 for g in hits if g < 0x400 and len(hits[g]) == 1]
from collections import Counter
print("implied font base(s):", [(hex(b), n) for b, n in Counter(offs).most_common(3)])

# 2. renderer code at RR $00:DBC0 (LoROM file 0x5BC0) and the step routine $00:DA76 (0x5A76)
for name, lo in (("glyph draw DBC0", 0x5BC0), ("char step DA76", 0x5A76), ("open msg D83C", 0x583C)):
    pat = rr[lo:lo + 24]
    found = [m.start() for m in re.finditer(re.escape(pat), z)]
    short = [m.start() for m in re.finditer(re.escape(pat[:12]), z)]
    print(f"{name}: 24-byte match {[hex(o) for o in found][:4]}, 12-byte {[hex(o) for o in short][:4]}")

# 3. text: encode with RR's table and search
tbl = {}
for line in open("/home/claude/zero4-champ-rr-english/tbl/jp.tbl", encoding="utf-8"):
    line = line.rstrip("\n")
    if "=" not in line or line.startswith("#"):
        continue
    h, ch = line.split("=", 1)
    if len(ch) == 1:
        tbl.setdefault(ch, bytes.fromhex(h))
for word in ("ゼロヨン", "チューン", "パーツ", "あかざわ", "セーブ", "まゆみ", "ショップ", "レース"):
    try:
        enc = b"".join(tbl[c] for c in word)
    except KeyError as e:
        print(word, "missing", e); continue
    n_rr = len(re.findall(re.escape(enc), rr))
    found = [m.start() for m in re.finditer(re.escape(enc), z)]
    print(f"{word} {enc.hex()}: RR {n_rr}, RR-Z {len(found)} {[hirom(o) for o in found[:3]]}")
