"""First-guess kanji reading for font glyphs 0x100-0x4FF by template matching against Noto Sans CJK JP.
Writes work/re/kanji_guess.tsv (glyph, best, score, 2nd, 3rd). Guesses only: confirm on labelled sheets.
  python tools/re/kanji_match.py"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import font  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FONTS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]
S = 24  # normalised size


def candidates():
    out = []
    for hi in range(0x30, 0x75):  # JIS X 0208 kanji rows 16-84 via EUC-JP
        for lo in range(0x21, 0x7F):
            try:
                c = bytes([hi | 0x80, lo | 0x80]).decode("euc_jp")
            except UnicodeDecodeError:
                continue
            out.append(c)
    out += list("々〆ヶ")
    return out


def norm(img):
    a = np.asarray(img, dtype=np.float32)
    ys, xs = np.nonzero(a > 0.5 * a.max()) if a.max() > 0 else ([], [])
    if len(ys) == 0:
        return np.zeros((S, S), np.float32)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    im = Image.fromarray((a / a.max() * 255).astype(np.uint8)).resize((S, S), Image.BILINEAR)
    v = np.asarray(im, dtype=np.float32) / 255
    v = v - v.mean()
    n = np.linalg.norm(v)
    return v / n if n else v


def render(c, path):
    f = ImageFont.truetype(path, 64, index=0)
    im = Image.new("L", (80, 80), 0)
    ImageDraw.Draw(im).text((8, 0), c, font=f, fill=255)
    return norm(im.resize((16, 16), Image.BOX).resize((64, 64), Image.NEAREST))


def main():
    rom = font.ROM.read_bytes()
    cands = candidates()
    mats = []
    for p in FONTS:
        mats.append(np.stack([render(c, p).ravel() for c in cands]))
    M = np.maximum if False else None
    out = ["glyph\tbest\tscore\tsecond\tthird"]
    for g in range(0x100, 0x500):
        gl = np.array(font.glyph(rom, g), dtype=np.uint8) * 255
        v = norm(Image.fromarray(gl).resize((64, 64), Image.NEAREST)).ravel()
        sc = np.max(np.stack([m @ v for m in mats]), axis=0)
        top = np.argsort(-sc)[:3]
        out.append(f"{g:04X}\t{cands[top[0]]}\t{sc[top[0]]:.3f}\t{cands[top[1]]}\t{cands[top[2]]}")
    (ROOT / "work" / "re").mkdir(parents=True, exist_ok=True)
    (ROOT / "work" / "re" / "kanji_guess.tsv").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("wrote work/re/kanji_guess.tsv")


if __name__ == "__main__":
    main()
