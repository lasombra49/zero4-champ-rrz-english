"""List the VS-menu immediates (bank $08 $F500-$FEFF): LDA #imm / STA dp for $56 (cells), $00/$01 (tilemap
address), $42 (string index), plus JSL targets and the CPY #row compares, in code order.
    python -X utf8 tools/re/vsmenu.py [START END]   (file offsets, default 0x047500 0x047F00)"""
import sys
from pathlib import Path

ROM = Path(__file__).resolve().parents[2] / "rom" / "Zero 4 Champ RR (Japan) (Rev 1).sfc"


def main(a):
    d = ROM.read_bytes()
    s, e = (int(a[0], 16), int(a[1], 16)) if a else (0x047500, 0x047F00)
    i = s
    while i < e:
        cpu = f"$08:{0x8000 | (i & 0x7FFF):04X}"
        if d[i] == 0xA9 and d[i + 2] == 0x85 and d[i + 3] in (0x56, 0x00, 0x01, 0x42):
            print(f"{i:06X} {cpu}  ${d[i + 3]:02X} = #${d[i + 1]:02X}")
            i += 4
            continue
        if d[i] == 0x22:
            t = d[i + 1] | d[i + 2] << 8 | d[i + 3] << 16
            if t in (0x00DD0C, 0x00D92A, 0x00D88F) or (t >> 16) == 0x08:
                print(f"{i:06X} {cpu}  JSL ${t:06X}")
                i += 4
                continue
        if d[i] in (0x5C, 0x6B):
            print(f"{i:06X} {cpu}  {'JML' if d[i] == 0x5C else 'RTL'}")
        if d[i] == 0xC0 and d[i + 2] in (0xD0, 0xF0):
            print(f"{i:06X} {cpu}  CPY #${d[i + 1]:02X}")
        i += 1


if __name__ == "__main__":
    main(sys.argv[1:])
