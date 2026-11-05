"""Guess each RR-Z kanji glyph ($CF:9000, 12x12) by template matching against a 12-dot JIS bitmap font.

    python -X utf8 tools/re/kanji_match.py FONT.font [--out work/re/kanji_guess.tsv]

FONT is plan9port's font/shinonome/k12.font (public domain Shinonome 12, read by tools/re/p9font.py). Both sides
are blurred and compared by cosine similarity over 1-pixel shifts. Writes index<TAB>top1<TAB>score<TAB>top2..5 and
a draft tbl/kanji_guess.txt; tbl/kanji.txt (the binding table) is only written by hand after review.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter  # noqa: E402 (scipy ships with opencv-contrib here; fallback below)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from p9font import load_font  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
BASE, COUNT = 0x0F9000, 0x548


def game_glyphs():
    z = ROM.read_bytes()
    out = np.zeros((COUNT, 12, 12), np.float32)
    for i in range(COUNT):
        b = z[BASE + i * 18:BASE + i * 18 + 18]
        for p in range(6):
            v = b[3 * p] << 16 | b[3 * p + 1] << 8 | b[3 * p + 2]
            for r, row in ((2 * p, v >> 12), (2 * p + 1, v & 0xFFF)):
                out[i, r] = [(row >> (11 - x)) & 1 for x in range(12)]
    return out


def jis_level(ch):
    """1 = JIS X 0208 level 1 (common kanji) or kana/symbol, 2 = level 2, 3 = outside JIS X 0208."""
    try:
        e = ch.encode("euc_jp")
    except UnicodeEncodeError:
        return 3
    if len(e) != 2:
        return 3
    return 1 if e[0] < 0xD0 else 2


PRIOR = {1: 0.0, 2: -0.04, 3: -0.08}  # a 1995 script favours common kanji: rare look-alikes need a clear lead


def candidates(font):
    chars, mats = [], []
    for cp, g in font.items():
        ch = chr(cp)
        if not ("぀" <= ch <= "ヿ" or "一" <= ch <= "鿿" or ch in "々〆〇ヶ・ー〜…‥※○●◎△▲▽▼□■◇◆☆★→←↑↓♪"):
            continue
        if jis_level(ch) == 3:
            continue
        m = np.zeros((12, 12), np.float32)
        h, w = min(12, g.shape[0]), min(12, g.shape[1])
        m[:h, :w] = g[:h, :w]
        chars.append(ch)
        mats.append(m)
    return chars, np.stack(mats)


def feats(arr, sigma=0.9):
    f = np.stack([gaussian_filter(a, sigma) for a in arr]).reshape(len(arr), -1)
    f -= f.mean(axis=1, keepdims=True)
    n = np.linalg.norm(f, axis=1, keepdims=True)
    return f / np.where(n == 0, 1, n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("font")
    ap.add_argument("--out", default=str(ROOT / "work" / "re" / "kanji_guess.tsv"))
    a = ap.parse_args()
    chars, cand = candidates(load_font(a.font))
    cf = feats(cand)
    games = game_glyphs()
    best = np.full((COUNT, len(chars)), -2.0, np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            shifted = np.roll(np.roll(games, dy, axis=1), dx, axis=2)
            best = np.maximum(best, feats(shifted) @ cf.T)
    best += np.array([PRIOR[jis_level(c)] for c in chars], np.float32)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for i in range(COUNT):
        if games[i].sum() == 0:
            lines.append(f"{i:03X}\t\t0\t")
            continue
        order = np.argsort(-best[i])[:5]
        lines.append(f"{i:03X}\t{chars[order[0]]}\t{best[i, order[0]]:.3f}\t" +
                     " ".join(f"{chars[j]}{best[i, j]:.2f}" for j in order[1:]))
    Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(a.out, COUNT, "glyphs,", len(chars), "candidates")


if __name__ == "__main__":
    main()
