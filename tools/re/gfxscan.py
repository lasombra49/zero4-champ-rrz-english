"""Scan the RR-Z ROM for tile blocks in RR's codec (tools/rr/z4gfx.py): header u16 ?, u16 tile count,
u16 mode-stream offset; a block is a hit when decoding its tiles consumes exactly the bytes up to the mode stream.

    python tools/re/gfxscan.py [--min 4]      -> prints offset, tiles, packed size, header word 0
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "rr"))
ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"


def try_block(d, off):
    if off + 6 > len(d):
        return None
    w0 = d[off] | d[off + 1] << 8
    n = d[off + 2] | d[off + 3] << 8
    mo = d[off + 4] | d[off + 5] << 8
    if n == 0 or n > 1024 or mo < 6 or off + mo + (n + 3) // 4 > len(d):
        return None
    modes = off + mo
    p = off + 6
    for i in range(n):
        m = d[modes + i // 4] >> (2 * (i % 4)) & 3
        if m == 1:
            p += 32
        elif m >= 2:
            if p + 4 > modes:
                return None
            mask = int.from_bytes(d[p:p + 4], "little")
            p += 4 + bin(mask).count("1")
        if p > modes:
            return None
    if p != modes:
        return None
    # unused mode bits in the last byte should be 0 for a real block
    return w0, n, mo + (n + 3) // 4


def scan(d, minimum):
    hits = []
    off = 0
    while off < len(d) - 6:
        r = try_block(d, off)
        if r and r[1] >= minimum:
            hits.append((off,) + r)
            off += r[2]
            continue
        off += 1
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=int, default=4)
    ap.add_argument("--rom", default=str(ROM))
    a = ap.parse_args()
    d = Path(a.rom).read_bytes()
    for off, w0, n, size in scan(d, a.min):
        print(f"{off:06X}  tiles {n:4d}  size {size:6d}  w0 {w0:04X}")


if __name__ == "__main__":
    main()
