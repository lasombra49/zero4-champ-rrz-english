"""Decode RR-Z bytes with RR's jp.tbl shifted by a constant (1-byte codes only; 2-byte kanji shown as <xxxx>)."""
import sys

z = open("/home/claude/zero4-champ-rrz-english/rom/Zero 4 Champ RR-Z (Japan).sfc", "rb").read()
shift = int(sys.argv[2]) if len(sys.argv) > 2 else -2
start = int(sys.argv[1], 16)
n = int(sys.argv[3]) if len(sys.argv) > 3 else 300
one = {}
for line in open("/home/claude/zero4-champ-rr-english/tbl/jp.tbl", encoding="utf-8"):
    line = line.rstrip("\n")
    if "=" not in line or line.startswith("#"):
        continue
    h, ch = line.split("=", 1)
    if len(h) == 2 and int(h, 16) >= 8:
        one[int(h, 16) + shift] = ch
out, i = [], start
while i < start + n:
    b = z[i]
    if b in one:
        out.append(one[b]); i += 1
    elif b == 0:
        out.append("¶"); i += 1
    elif 1 <= b <= 4:
        out.append(f"<{b:02x}{z[i+1]:02x}>"); i += 2
    else:
        out.append(f"[{b:02x}]"); i += 1
print("".join(out))
