"""Render a ROM region as 1bpp glyphs to a PNG, to find and identify the font.

    python -X utf8 tools/re/fontview.py OFFSET COUNT OUT.png [--mode rr16|rows8|rows16] [--cols 16]

rr16: RR's layout (32 bytes/glyph: left 8 px column rows 0-15, then right column).
rows16: 16 px wide rows, 2 bytes per row, 16 rows (32 bytes/glyph).
rows8: 8x8, 1 byte per row (8 bytes/glyph).
"""
import argparse
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"

ap = argparse.ArgumentParser()
ap.add_argument("offset", type=lambda s: int(s, 16))
ap.add_argument("count", type=int)
ap.add_argument("out")
ap.add_argument("--mode", default="rr16", choices=["rr16", "rows8", "rows16", "z8x16", "k12"])
ap.add_argument("--cols", type=int, default=16)
ap.add_argument("--zoom", type=int, default=3)
ap.add_argument("--rom", default=str(ROM))
a = ap.parse_args()
d = Path(a.rom).read_bytes()
size, w, h = {"rr16": (32, 16, 16), "rows16": (32, 16, 16), "rows8": (8, 8, 8),
              "z8x16": (16, 8, 16), "k12": (18, 12, 12)}[a.mode]
rows = (a.count + a.cols - 1) // a.cols
img = Image.new("L", (a.cols * (w + 1), rows * (h + 1)), 90)
px = img.load()
for g in range(a.count):
    b = d[a.offset + g * size:a.offset + (g + 1) * size]
    ox, oy = (g % a.cols) * (w + 1), (g // a.cols) * (h + 1)
    for y in range(h):
        for x in range(w):
            if a.mode == "rr16":
                byte = b[y + (16 if x >= 8 else 0)]
            elif a.mode == "rows16":
                byte = b[y * 2 + (x >> 3)]
            elif a.mode == "k12":  # RR-Z kanji: 3 bytes per row pair, 12 bits each, big-endian nibbles
                t = b[(y >> 1) * 3:(y >> 1) * 3 + 3]
                bits = (t[0] << 16 | t[1] << 8 | t[2])
                row = bits >> 12 if y % 2 == 0 else bits & 0xFFF
                px[ox + x, oy + y] = 255 if row >> (11 - x) & 1 else 0
                continue
            else:
                byte = b[y]
            px[ox + x, oy + y] = 255 if byte >> (7 - (x & 7)) & 1 else 0
img = img.resize((img.width * a.zoom, img.height * a.zoom), Image.NEAREST)
img.save(a.out)
print(a.out, img.size)
