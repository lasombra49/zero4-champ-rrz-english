"""English VWF font for RR-Z, built from the game's own Latin glyphs (decision D7, as RR's tools/mkfont.py).

The 1-byte font at $CF:EF10 is 8x16, one byte per row (MSB = left), glyph = code - 6. Each Latin glyph is
rewritten in place cropped to its ink (so it starts at x = 0; asm/vwf.asm's left table is then all 0) and its
advance is ink width + 1. Marks English needs and the game lacks are drawn (ART) into 1-byte codes the script
never uses (tools: the usage scan in docs/re/text.md): space DB (4 px), comma 55, apostrophe B7, double quote
C9, hyphen CA. Kana, kanji, the full-width space 86 and the long dash 83 are untouched.

Writes asm/gen/font.asm (glyph bytes), build/vwf_tables.asm (left = 0, advance per code) and tbl/en.tbl
(jp.tbl + ASCII).    python3 -X utf8 tools/mkfont.py [--sheet work/qa/font_en.png]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
FONT = 0x0FEF10
SPACE, SPACE_W = 0xDB, 4
# ASCII -> game code whose glyph is cropped and reused
REUSE = {**{chr(48 + i): 0x5E + i for i in range(10)}, **{chr(65 + i): 0x68 + i for i in range(26)},
         **{chr(97 + i): 0xE6 + i for i in range(26)},
         "&": 0x58, "%": 0x5C, "?": 0x84, "!": 0x85, "/": 0xD7, "(": 0xDC, ")": 0xDD, ":": 0xE3}
# drawn marks: code -> (ascii, rows top first, '#' = ink); baseline is row 12 (capitals rows 1-12)
ART = {
    0x82: (".", ["."] * 12 + ["#"] + ["."] * 3),
    0x55: (",", ["."] * 12 + ["#", "#"] + ["."] * 2),
    0xB7: ("'", ["."] + ["#", "#"] + ["."] * 13),
    0xC9: ('"', ["..."] + ["#.#", "#.#"] + ["..."] * 13),
    0xCA: ("-", ["..."] * 7 + ["###"] + ["..."] * 8),
}


# drawn into blank, unused 12x12 kanji slots ($CF:9000, 18 bytes each, index = code - 0x100); pen +12 px
KANJI = 0x0F9000
KANJI_ART = {
    0x106: ("{ball}", ["............",      # pachinko ball: the unit after ball prices ("00{ball}")
                       "............",
                       "...#####....",
                       "..#######...",
                       ".##..#####..",
                       ".##.######..",
                       ".#########..",
                       ".#########..",
                       ".#########..",
                       "..#######...",
                       "...#####....",
                       "............"]),
}


def kanji_bytes(art):
    rows = [sum(0x800 >> x for x, c in enumerate(r) if c == "#") for r in art]
    out = []
    for i in range(0, 12, 2):
        v = (rows[i] << 12) | rows[i + 1]
        out += [v >> 16, (v >> 8) & 0xFF, v & 0xFF]
    return out


def glyph(d, code):
    o = FONT + (code - 6) * 16
    return list(d[o:o + 16])


def crop(rows):
    ink = 0
    for r in rows:
        ink |= r
    cols = [c for c in range(8) if ink & (0x80 >> c)]
    if not cols:
        return rows, 0
    return [(r << cols[0]) & 0xFF for r in rows], cols[-1] - cols[0] + 1


def from_art(art):
    w = max(len(r) for r in art)
    return [sum(0x80 >> x for x, c in enumerate(r) if c == "#") for r in art], w


# fixed-cell copies for text drawn in 8 px cells outside the VWF (tools/modtext.py: pachinko, mahjong, mysteries):
# the game's original, uncropped glyph in a kana slot English never uses (a cropped narrow I left a gap there)
FIXED = {0x49: 0x70}          # ぢ slot <- the original "I"
# Centred copies of the other narrow glyphs, in kana slots no English string uses (2026-12-18: the name-entry
# keyboard showed "ABCDEFGHI J" / "kl mnop": its keys are 8 px cells and a cropped glyph sits at the left edge).
# Each copy is the English glyph moved to the middle of its cell; vwf_left = that shift and vwf_adv = the
# glyph's own advance, so text the VWF draws (a hero name typed with these keys) looks the same as with the
# normal codes, while 8 px cells (keyboard, file select, minigame text) show the letter centred.
CELL = {"i": 0x4A, "l": 0x5D, ".": 0xE0, ",": 0xDF, "'": 0x35, "-": 0x36, "!": 0x37}   # づ ヶ ヵ ヴ ぁ ぃ ぅ
CELL_MID = 3                  # ink centre column of the wide letters (cols 0-6)


def cell_glyph(d, ch):
    """The game's original 8x16 glyph for ch, for graphics drawn in 8 px cells. The original "I" sits in
    columns 3-5 while the wide capitals span 0-6 (centre 3), so it read as "RANK ING": moved left one column."""
    g = glyph(d, REUSE[ch])
    if ch == "I":
        g = [(r << 1) & 0xFF for r in g]
    return g


def cell_code(ch):
    """The 1-byte code to put in an 8 px cell for ch: the centred copy when there is one, else None."""
    if ch == "I":
        return next(iter(FIXED))
    return CELL.get(ch)


# the game's p and q sit almost on the baseline (bowl rows 5-9, stem to row 13), so "p" reads as a small capital
# P (playtest 2026-11-12): moved down 2 rows, stem cut back to row 13, because a box's bottom border covers rows
# 14-15 of its last line (g, y, j keep the original shape: their hooks need those rows)
DROP = {"p": 2, "q": 2}
LAST_ROW = 13

# One x-height (user, 2026-12-16: "the font is a different size depending on the letter"): the game's lowercase
# tops ranged over rows 5-7 (a e m n at 5, c w x p q at 7). These letters are redrawn so every x-height letter
# spans rows 6-12 like o r s u v z, descenders end on row 13 (a box border covers rows 14-15), and the t / f bars
# sit on row 6. Same advances as before, so no line widths change.
XH = {
    "a": (6, ".###..", "....#.", ".####.", "#...#.", "#...#.", "#...#.", ".###.#"),
    "c": (6, ".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "e": (6, ".###.", "#...#", "#...#", "#####", "#....", "#...#", ".###."),
    "m": (6, "###.##.", "#..#..#", "#..#..#", "#..#..#", "#..#..#", "#..#..#", "#..#..#"),
    "n": (6, "####.", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#"),
    "w": (6, "#..#..#", "#..#..#", "#..#..#", "#..#..#", "#..#..#", "#..#..#", ".##.##."),
    "x": (6, "#....#", ".#..#.", ".#..#.", "..##..", ".#..#.", ".#..#.", "#....#"),
    "g": (6, ".####", "#...#", "#...#", "#...#", ".####", "....#", "#...#", ".###."),
    "p": (6, "####.", "#...#", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "q": (6, ".####", "#...#", "#...#", "#...#", ".####", "....#", "....#", "....#"),
    "b": (1, "#....", "#....", "#....", "#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "d": (1, "....#", "....#", "....#", "....#", "....#", ".####", "#...#", "#...#", "#...#", "#...#", "#...#", ".####"),
    "h": (1, "#....", "#....", "#....", "#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#"),
    "r": (6, "#.###", "##...", "#....", "#....", "#....", "#....", "#...."),
    "j": (4,"....#", ".....", "....#", "....#", "....#", "....#", "....#", "....#", "#...#", ".###."),
    "t": (4, ".#...", ".#...", "####.", ".#...", ".#...", ".#...", ".#...", ".#...", "..###"),
    "f": (2, "..##.", ".#..#", ".#...", ".#...", "#####", ".#...", ".#...", ".#...", ".#...", ".#...", ".#..."),
}


def xh_glyph(spec):
    top, *art = spec
    rows = [0] * 16
    for i, r in enumerate(art):
        rows[top + i] = sum(0x80 >> x for x, c in enumerate(r) if c == "#")
    assert top + len(art) - 1 <= LAST_ROW
    return rows


def build(d, left=None):
    glyphs, adv, amap = {}, [8] * 256, {}
    left = [0] * 256 if left is None else left
    for code, src in FIXED.items():
        glyphs[code] = cell_glyph(d, next(c for c, s in REUSE.items() if s == src))
        ink = 0
        for r in glyphs[code]:
            ink |= r
        cols = [c for c in range(8) if ink & (0x80 >> c)]
        left[code], adv[code] = cols[0], cols[-1] - cols[0] + 2
    for ch, code in REUSE.items():
        g, w = crop(glyph(d, code))
        if ch in XH:                       # redrawn on the common x-height; the game's advance is kept
            glyphs[code], adv[code], amap[ch] = xh_glyph(XH[ch]), w + 1, code
            continue
        if ch in DROP:
            n = DROP[ch]
            assert not any(g[16 - n:]), ch
            g = ([0] * n + g[:16 - n])[:LAST_ROW + 1] + [0] * (15 - LAST_ROW)
        glyphs[code], adv[code], amap[ch] = g, w + 1, code
    for code, (ch, art) in ART.items():
        g, w = from_art(art)
        glyphs[code], adv[code], amap[ch] = g, w + 1, code
    glyphs[SPACE], adv[SPACE] = [0] * 16, SPACE_W
    for ch, code in CELL.items():
        src = amap[ch]
        w = adv[src] - 1
        off = CELL_MID - (w - 1) // 2
        glyphs[code], adv[code], left[code] = [r >> off for r in glyphs[src]], adv[src], off
    return glyphs, adv, amap


def english_glyphs():
    """char -> (16 rows of 8-bit masks, VWF advance) of the English font, from the original ROM: for tools
    that draw English into graphics (the built ROM only has these glyphs after asar runs)."""
    glyphs, adv, amap = build(ROM.read_bytes())
    out = {ch: (glyphs[code], adv[code]) for ch, code in amap.items()}
    out[" "] = (glyphs[SPACE], adv[SPACE])
    return out


def main():
    d = ROM.read_bytes()
    left = [0] * 256
    glyphs, adv, amap = build(d, left)
    gen = ROOT / "asm" / "gen"
    gen.mkdir(parents=True, exist_ok=True)
    lines = ["; generated by tools/mkfont.py: English glyphs written over the game's 1-byte font ($CF:EF10)",
             "hirom"]
    for code, g in sorted(glyphs.items()):
        o = FONT + (code - 6) * 16
        lines.append(f"org ${0xC00000 | o:06X} : db " + ",".join(f"${b:02X}" for b in g))
    for code, (_, art) in KANJI_ART.items():
        o = KANJI + (code - 0x100) * 18
        lines.append(f"org ${0xC00000 | o:06X} : db " + ",".join(f"${b:02X}" for b in kanji_bytes(art)))
    (gen / "font.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    rows = lambda t: "\n".join("    db " + ",".join(f"${v:02X}" for v in t[i:i + 16]) for i in range(0, 256, 16))
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "vwf_tables.asm").write_text(
        f"; generated by tools/mkfont.py\nvwf_left:\n{rows(left)}\nvwf_adv:\n{rows(adv)}\n")
    jp = (ROOT / "tbl" / "jp.tbl").read_text(encoding="utf-8").splitlines()
    drop = {f"{c:02X}" for c in list(ART) + [SPACE]}
    keep = [ln for ln in jp if ln.split("=")[0] not in drop and not (len(ln.split("=")[0]) == 2 and
                                                                     ln.split("=", 1)[-1] in amap)]
    names = {f"{c:04X}": t for c, (t, _) in KANJI_ART.items()}
    keep = [f"{ln.split('=')[0]}={names[ln.split('=')[0]]}" if ln.split("=")[0] in names else ln for ln in keep]
    en = ["# en.tbl = jp.tbl + ASCII for the English VWF font (generated by tools/mkfont.py)"] + keep
    en += [f"{code:02X}={ch}" for ch, code in amap.items()] + [f"{SPACE:02X}= "]
    (ROOT / "tbl" / "en.tbl").write_text("\n".join(en) + "\n", encoding="utf-8")
    print(f"font: {len(glyphs)} glyphs, en.tbl {len(amap) + 1} ASCII")
    if "--sheet" in sys.argv:
        sheet(glyphs, adv, amap, sys.argv[sys.argv.index("--sheet") + 1])


def sheet(glyphs, adv, amap, out, text='The quick brown fox jumps over the lazy dog. "Zero-Yon" 1995, Gan-san\'s '
                                        'shop! (Akazawa?) 400m: 100% & 2/3.'):
    from PIL import Image
    z = 3
    im = Image.new("RGB", (len(text) * 8 * z + 8, 18 * z), (40, 40, 110))
    px = im.load()
    x = 2
    for ch in text:
        code = SPACE if ch == " " else amap[ch]
        for y, r in enumerate(glyphs[code]):
            for xx in range(8):
                if r & (0x80 >> xx):
                    for a in range(z):
                        for b in range(z):
                            px[(x + xx) * z + a, (1 + y) * z + b] = (255, 255, 255)
        x += adv[code]
    im.crop((0, 0, (x + 2) * z, 18 * z)).save(out)


if __name__ == "__main__":
    main()
