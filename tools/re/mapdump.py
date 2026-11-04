"""Print a SNES BG tilemap from a VRAM dump as tile numbers (hex), one screen row per line.

    python tools/re/mapdump.py VRAM.bin --map-at HEX(byte) [--w 64] [--h 32] [--rows a-b] [--cols a-b] [--blank N]
Each cell prints as TTT (tile number) with a suffix: palette digit, then h/v flip marks. Cells whose tile equals
--blank (hex) print as dots. 64-wide maps are two 32x32 screens side by side (screen 1 at +0x800 bytes)."""
import argparse
from pathlib import Path


def entry(v, x, y, w):
    scr = (x // 32) + (y // 32) * (w // 32)
    o = scr * 0x800 + ((y % 32) * 32 + (x % 32)) * 2
    return v[o] | v[o + 1] << 8


def rng(s, n):
    if not s:
        return range(n)
    a, b = s.split("-")
    return range(int(a), int(b) + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vram")
    ap.add_argument("--map-at", required=True)
    ap.add_argument("--w", type=int, default=64)
    ap.add_argument("--h", type=int, default=32)
    ap.add_argument("--rows")
    ap.add_argument("--cols")
    ap.add_argument("--blank", default=None)
    a = ap.parse_args()
    v = Path(a.vram).read_bytes()[int(a.map_at, 16):]
    blank = int(a.blank, 16) if a.blank else None
    cols = rng(a.cols, a.w)
    print("    " + " ".join(f"{c:>5}" for c in cols))
    for y in rng(a.rows, a.h):
        cells = []
        for x in cols:
            e = entry(v, x, y, a.w)
            t = e & 0x3FF
            if blank is not None and t == blank:
                cells.append("  .  ")
                continue
            pal = (e >> 10) & 7
            fl = ("h" if e & 0x4000 else "") + ("v" if e & 0x8000 else "")
            cells.append(f"{t:03X}{pal}{fl:<1}"[:5].ljust(5))
        print(f"{y:>3} " + " ".join(cells))


if __name__ == "__main__":
    main()
