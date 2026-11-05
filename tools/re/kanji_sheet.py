"""Labelled sheets for reading RR-Z kanji by eye: index, the game glyph (zoomed) and the matcher's guess.

    python -X utf8 tools/re/kanji_sheet.py [--from 0x000 --to 0x548] [--per 96] [--all]

Only glyphs the script uses (from the message table, tools/re/kanji_usage via tbl/jp.tbl) unless --all.
Reads work/re/kanji_guess.tsv (tools/re/kanji_match.py); a filled tbl/kanji.txt entry is shown instead and
marked green. Writes work/re/kanji_sheet_NN.png.
"""
import argparse
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "tools"))
from kanji_match import game_glyphs  # noqa: E402
from tbl import Table  # noqa: E402

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def used_kanji():
    t = Table.load(ROOT / "tbl" / "jp.tbl")
    z = (ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc").read_bytes()
    seen = set()
    for i in range(0x0F4A41, 0x0F4A41 + 3 * 4510, 3):
        e = (z[i + 2] & 0x3F) << 16 | int.from_bytes(z[i:i + 2], "little")
        if e in seen:
            continue
        seen.add(e)
    out = set()
    for e in seen:
        s, _ = t.decode(z, e, maxlen=4000)
        out.update(int(k, 16) - 0x100 for k in re.findall(r"\{k([0-9A-F]{3})\}", s))
    # kanji already read appear as characters: map them back through the table
    rev = {v: k for k, v in t.dec.items() if len(k) == 2 and k[0] <= 6}
    for e in seen:
        s, _ = t.decode(z, e, maxlen=4000)
        for ch in s:
            if ch in rev:
                out.add(int.from_bytes(rev[ch], "big") - 0x100)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="lo", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--to", dest="hi", type=lambda s: int(s, 0), default=0x548)
    ap.add_argument("--per", type=int, default=96)
    ap.add_argument("--cols", type=int, default=12)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    guess = {}
    gfile = ROOT / "work" / "re" / "kanji_guess.tsv"
    for line in gfile.read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        guess[int(f[0], 16)] = f[1]
    from mktbl import read_kanji
    known = read_kanji()
    idx = sorted(i for i in (range(a.lo, a.hi) if a.all else used_kanji()) if a.lo <= i < a.hi)
    g = game_glyphs()
    font = ImageFont.truetype(FONT, 30)
    small = ImageFont.truetype(FONT, 13)
    cw, chh = 112, 52
    out = ROOT / "work" / "re"
    for s in range(0, len(idx), a.per):
        part = idx[s:s + a.per]
        rows = (len(part) + a.cols - 1) // a.cols
        img = Image.new("RGB", (a.cols * cw, rows * chh), "white")
        d = ImageDraw.Draw(img)
        for n, i in enumerate(part):
            x, y = (n % a.cols) * cw, (n // a.cols) * chh
            d.rectangle([x, y, x + cw - 1, y + chh - 1], outline=(180, 180, 180))
            d.text((x + 2, y + 1), f"{i:03X}", fill=(0, 0, 160), font=small)
            for r in range(12):
                for c in range(12):
                    if g[i, r, c]:
                        d.rectangle([x + 4 + c * 3, y + 16 + r * 3, x + 6 + c * 3, y + 18 + r * 3], fill="black")
            ch = known.get(i) or guess.get(i, "")
            d.text((x + 50, y + 8), ch, fill=(0, 140, 0) if i in known else (200, 0, 0), font=font)
        path = out / f"kanji_sheet_{s // a.per:02d}.png"
        img.save(path)
        print(path, f"{part[0]:03X}-{part[-1]:03X}", len(part))


if __name__ == "__main__":
    main()
