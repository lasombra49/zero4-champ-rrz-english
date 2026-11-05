"""RR-Z event VM ($D0:8492, opcode table $D0:84AF): estimate each opcode's argument bytes from its handler.

Linear scan of the handler (D0 stub, then the JSL/JMP target): count INY/DEY until the first STY $04 or a
jump to the shared goto helper $E1:2EAC. Prints a table; tools/re/evdis.py uses OPLEN (checked by traces).
    python3 tools/re/evops.py [ROM]
"""
import struct
import sys

ROM = sys.argv[1] if len(sys.argv) > 1 else "rom/Zero 4 Champ RR-Z (Japan).sfc"
d = open(ROM, "rb").read()
off = lambda a: ((a >> 16) & 0x3F) << 16 | (a & 0xFFFF)
LEN = {}  # instruction lengths for the opcodes we meet (M/X 16-bit by default)
import importlib.util, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from skill import SCRIPTS
spec = importlib.util.spec_from_file_location("dis", os.path.join(SCRIPTS, "dis65816.py"))
dis = importlib.util.module_from_spec(spec); spec.loader.exec_module(dis)


def size(op, m16=True, x16=True):
    mn, mode = dis.OPS[op]
    if mode == "immM": return 3 if m16 else 2
    if mode == "immX": return 3 if x16 else 2
    if mode in dis.SIZE: return dis.SIZE[mode]
    if mode in ("rel", "imm8", "dp", "dpx", "dpy", "idp", "idpx", "idpy", "ildp", "ildpy", "sr", "sry"): return 2
    return 1


def scan(a, depth=0):
    y = 0
    m16 = x16 = True
    for _ in range(200):
        o = off(a); op = d[o]
        if op == 0x84 and d[o + 1] == 0x04: return y, "sty"
        if op == 0xC8: y += 1
        if op == 0x88: y -= 1
        if op == 0x4C and struct.unpack_from("<H", d, o + 1)[0] == 0x2EAC and (a >> 16) == 0xE1: return y, "goto"
        if op in (0x60, 0x6B): return y, "ret"
        if op in (0x22, 0x5C) and depth < 2:   # JSL/JML into handler code
            t = d[o + 1] | d[o + 2] << 8 | d[o + 3] << 16
            if t >> 16 == 0xE1:
                r = scan(t, depth + 1)
                return y + r[0], r[1]
        if op == 0x4C and depth < 2:
            t = (a & 0xFF0000) | struct.unpack_from("<H", d, o + 1)[0]
            r = scan(t, depth + 1)
            return y + r[0], r[1]
        if op == 0xE2: m16 = not (d[o + 1] & 0x20); x16 = x16 and not (d[o + 1] & 0x10)
        if op == 0xC2:
            if d[o + 1] & 0x20: m16 = True
            if d[o + 1] & 0x10: x16 = True
        a = (a & 0xFF0000) | ((a + size(op, m16, x16)) & 0xFFFF)
    return y, "?"


if __name__ == "__main__":
    for i in range(153):
        h = 0xD00000 | struct.unpack_from("<H", d, 0x1084AF + 2 * i)[0]
        y, how = scan(h)
        print(f"{2*i:04X} {h:06X} args={y:3d} {how}")
