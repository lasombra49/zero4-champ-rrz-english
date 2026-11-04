"""Labelled review sheet: glyph (zoomed) + code + current reading (tbl/kanji.txt, else the template guess).
  python tools/re/kanji_sheet.py FIRST LAST OUT.png [--cols 16]"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import font  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
JP = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def readings():
    r = {}
    g = ROOT / "work" / "re" / "kanji_guess.tsv"
    if g.exists():
        for line in g.read_text(encoding="utf-8").splitlines()[1:]:
            p = line.split("\t")
            r[int(p[0], 16)] = ("?" + p[1], float(p[2]))
    k = ROOT / "tbl" / "kanji.txt"
    if k.exists():
        for line in k.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                a, b = line.split("=", 1)
                r[int(a, 16)] = (b, 1.0)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("first", type=lambda x: int(x, 16))
    ap.add_argument("last", type=lambda x: int(x, 16))
    ap.add_argument("out")
    ap.add_argument("--cols", type=int, default=16)
    a = ap.parse_args()
    rom = font.ROM.read_bytes()
    rd = readings()
    z, cw, ch = 3, 56, 80
    n = a.last - a.first + 1
    rows = (n + a.cols - 1) // a.cols
    im = Image.new("RGB", (a.cols * cw, rows * ch), (30, 30, 45))
    d = ImageDraw.Draw(im)
    lab = ImageFont.truetype(JP, 18)
    small = ImageFont.load_default()
    for i in range(n):
        g = a.first + i
        x0, y0 = (i % a.cols) * cw, (i // a.cols) * ch
        for y, row in enumerate(font.glyph(rom, g)):
            for x, b in enumerate(row):
                if b:
                    d.rectangle((x0 + 4 + x * z, y0 + y * z, x0 + 4 + x * z + z - 1, y0 + y * z + z - 1), fill=(255, 255, 255))
        txt, sc = rd.get(g, ("", 0))
        col = (120, 255, 120) if not txt.startswith("?") else ((255, 200, 80) if sc >= 0.7 else (255, 90, 90))
        d.text((x0 + 4, y0 + 49), "%03X" % g, fill=(160, 160, 160), font=small)
        d.text((x0 + 30, y0 + 50), txt.lstrip("?"), fill=col, font=lab)
    im.save(a.out)


if __name__ == "__main__":
    main()
