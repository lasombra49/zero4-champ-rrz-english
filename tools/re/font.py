"""Zero4 Champ RR font: 16x16 1bpp, 32 bytes/glyph, left 8px column (16 bytes) then right column.
Glyph g < 0x400 at file 0x58000 + g*32 (bank $0B); g >= 0x400 at 0x178000 + (g-0x400)*32 (bank $2F).
  python tools/re/font.py sheet OUT.png [FIRST LAST]   labelled sheet of glyphs"""
import sys
from pathlib import Path

ROM = Path(__file__).resolve().parents[2] / "rom" / "Zero 4 Champ RR (Japan) (Rev 1).sfc"


def glyph_off(g):
    return 0x58000 + g * 32 if g < 0x400 else 0x178000 + (g - 0x400) * 32


def glyph(rom, g):
    o = glyph_off(g)
    # bytes 0-15: left 8px column, rows 0-15; bytes 16-31: right column (the renderer copies them as two 8x16 tiles)
    return [[(rom[o + r + (16 if x >= 8 else 0)] >> (7 - (x & 7))) & 1 for x in range(16)] for r in range(16)]


def sheet(out, first=0, last=0x7FF, cols=32, z=2):
    from PIL import Image, ImageDraw
    rom = ROM.read_bytes()
    n = last - first + 1
    rows = (n + cols - 1) // cols
    cw, ch = 16 * z + 4, 16 * z + 12
    im = Image.new("RGB", (cols * cw + 30, rows * ch), (40, 40, 60))
    d = ImageDraw.Draw(im)
    for i in range(n):
        g = first + i
        x0, y0 = 30 + (i % cols) * cw, (i // cols) * ch
        if i % cols == 0:
            d.text((0, y0 + 10), "%03X" % g, fill=(255, 255, 0))
        d.text((x0, y0 + 16 * z), "%02X" % (g & 0xFF), fill=(150, 150, 150))
        for y, row in enumerate(glyph(rom, g)):
            for x, b in enumerate(row):
                if b:
                    d.rectangle((x0 + x * z, y0 + y * z, x0 + x * z + z - 1, y0 + y * z + z - 1), fill=(255, 255, 255))
    im.save(out)


if __name__ == "__main__":
    if sys.argv[1] == "sheet":
        a = [int(x, 16) for x in sys.argv[3:5]]
        sheet(sys.argv[2], *a)
