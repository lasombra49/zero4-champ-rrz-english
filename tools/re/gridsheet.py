"""Render 2bpp/4bpp SNES tiles as a labelled grid (tile numbers on rows/cols) for reading tile footprints.

    python tools/re/gridsheet.py FILE OUT.png [--bpp 2] [--at HEX] [--count N] [--cols 16] [--zoom 3] [--base HEX]
--base is the tile number of the first tile (e.g. 0x000 for BG3 chr at the block start); labels are base + index."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

GREY = [(16, 16, 48), (90, 90, 150), (255, 255, 255), (255, 220, 60),
        (200, 60, 60), (60, 200, 60), (60, 60, 200), (200, 200, 60),
        (200, 60, 200), (60, 200, 200), (120, 120, 120), (255, 128, 0),
        (128, 255, 0), (0, 128, 255), (255, 0, 128), (180, 180, 180)]


def decode(data, off, bpp):
    size = 8 * bpp
    t = data[off:off + size]
    px = [[0] * 8 for _ in range(8)]
    for r in range(8):
        for p in range(bpp):
            b = t[(p // 2) * 16 + 2 * r + (p & 1)]
            for c in range(8):
                px[r][c] |= ((b >> (7 - c)) & 1) << p
    return px


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("out")
    ap.add_argument("--bpp", type=int, default=2)
    ap.add_argument("--at", default="0")
    ap.add_argument("--count", type=int)
    ap.add_argument("--cols", type=int, default=16)
    ap.add_argument("--zoom", type=int, default=3)
    ap.add_argument("--base", default="0")
    a = ap.parse_args()
    data = Path(a.file).read_bytes()
    at, base, size = int(a.at, 16), int(a.base, 16), 8 * a.bpp
    n = a.count or (len(data) - at) // size
    rows = (n + a.cols - 1) // a.cols
    cell, lab = 8 * a.zoom + 1, 34
    img = Image.new("RGB", (lab + a.cols * cell, 14 + rows * cell), (0, 0, 0))
    d = ImageDraw.Draw(img)
    for c in range(a.cols):
        d.text((lab + c * cell + 2, 1), f"{c:X}", fill=(255, 255, 0))
    for i in range(n):
        r, c = divmod(i, a.cols)
        if c == 0:
            d.text((1, 14 + r * cell + cell // 3), f"{base + i:03X}", fill=(255, 255, 0))
        px = decode(data, at + i * size, a.bpp)
        x0, y0 = lab + c * cell, 14 + r * cell
        for y in range(8):
            for x in range(8):
                d.rectangle([x0 + x * a.zoom, y0 + y * a.zoom, x0 + x * a.zoom + a.zoom - 1,
                             y0 + y * a.zoom + a.zoom - 1], fill=GREY[px[y][x]])
    img.save(a.out)
    print(f"{a.out}: {n} tiles, {rows} rows")


if __name__ == "__main__":
    main()
