"""Mahjong drawn hand in English: the 流局 card and the テンパイ / ノーテン name cards.

    python3 -X utf8 tools/mjdraw.py   -> build/gfxmjdraw.bin + asm/gen/mjdraw.asm (run by build.py)

When a hand runs out of tiles, BG1 shows a tall paper card 流局 (brush, grey 1-3 / C / D on paper E, border 4) in
the middle and, at each seat, a name card テンパイ (blue 9) or ノーテン (red 5): horizontal 8 x 2 tiles at the top
and bottom seats, vertical 2 x 8 at the sides. All of it is system-1 LZ block #37 ($C5:48C4, 96 tiles, decoded to
$7E:4000 and shown as BG1 tiles $100+, palette 3):
  card body      tiles $00-$1F (4 wide x 8 rows); its bottom row ($40 $57 $57 $48 / $5F $3B $3B $28 v-flipped)
                 holds the seal and borrows $3B and $28 from the ノーテン card
  テンパイ        horizontal $20-$27 / $30-$37; vertical [20 41 / 50 51] [42 43 / 52 53] [44 45 / 54 55] [46 47 / 56 37]
  ノーテン        horizontal $28-$2F / $38-$3F; vertical [28 49 / 58 59] [4A 4B / 5A 5B] [4C 4D / 5C 5D] [4E 4F / 5E 3F]
The corner tiles ($20 $37 $28 $3F) serve both orientations and $3B is also the card's bottom edge, so the
lettering keeps out of them: horizontal text in x 8-55 (NOTEN as NO TEN, its gap on $3B), vertical text in rows
8-55. English: DRAW stacked on the card (5 x 7 capitals of tools/luminous.py at 2x, black 1 with a light grey D
edge), TENPAI / NOTEN on the name cards (bold capitals). The new block goes to $F8:8000 and table entry 37 points
there.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402
import luminous  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
TABLE = 0x050000
IDX = 37
DEST, DEST_END = 0xF88000, 0xF8A000
PAPER, BORDER = 0xE, 4
CARD = [[4 * r + c for c in range(4)] for r in range(8)]
H_TENPAI = [list(range(0x20, 0x28)), list(range(0x30, 0x38))]
H_NOTEN = [list(range(0x28, 0x30)), list(range(0x38, 0x40))]
V_TENPAI = [[0x20, 0x41], [0x50, 0x51], [0x42, 0x43], [0x52, 0x53], [0x44, 0x45], [0x54, 0x55], [0x46, 0x47],
            [0x56, 0x37]]
V_NOTEN = [[0x28, 0x49], [0x58, 0x59], [0x4A, 0x4B], [0x5A, 0x5B], [0x4C, 0x4D], [0x5C, 0x5D], [0x4E, 0x4F],
           [0x5E, 0x3F]]
F5 = luminous.F5


def block(d):
    o = TABLE + 6 * IDX
    return bytearray(lz.decompress(d, (d[o + 2] & 0x3F) << 16 | d[o + 1] << 8 | d[o])[0])


def get(t, ti, x, y):
    return sum(((t[ti * 32 + (p // 2) * 16 + 2 * y + (p & 1)] >> (7 - x)) & 1) << p for p in range(4))


def put(t, ti, x, y, v):
    for p in range(4):
        i = ti * 32 + (p // 2) * 16 + 2 * y + (p & 1)
        t[i] = (t[i] & ~(1 << (7 - x)) & 0xFF) | (((v >> p) & 1) << (7 - x))


def blank(t, rows):
    """The card's pixels with everything inside the border repainted as paper."""
    h, w = 8 * len(rows), 8 * len(rows[0])
    px = [[get(t, rows[y // 8][x // 8], x % 8, y % 8) for x in range(w)] for y in range(h)]
    for y in range(h):
        for x in range(w):
            edge = x in (0, w - 1) or y == 0 or (y == h - 1 and rows is not CARD)
            if not (edge and px[y][x] == BORDER):      # brush greys inside use colour 4 too
                px[y][x] = PAPER
    return px


def write(t, rows, px, only=None):
    for y in range(len(px)):
        for x in range(len(px[0])):
            ti = rows[y // 8][x // 8]
            if only is None or ti in only:
                put(t, ti, x % 8, y % 8, px[y][x])


def bold(ch, sy=1):
    """5 x 7 capital, each stroke one pixel wider to the right; rows repeated sy times."""
    g = F5[ch]
    out = []
    for row in g:
        r = ["."] * 6
        for x, v in enumerate(row):
            if v == "#":
                r[x] = r[x + 1] = "#"
        out += ["".join(r)] * sy
    return out


def big(ch):
    """5 x 7 capital at 2x (10 x 14)."""
    out = []
    for row in F5[ch]:
        r = "".join(v * 2 for v in row)
        out += [r, r]
    return out


def stamp(px, g, x0, y0, ink, edge=None):
    on = {(x0 + x, y0 + y) for y, row in enumerate(g) for x, v in enumerate(row) if v == "#"}
    if edge is not None:
        for (x, y) in on:
            for dx, dy in ((1, 0), (0, 1), (1, 1)):
                if (x + dx, y + dy) not in on and px[y + dy][x + dx] == PAPER:
                    px[y + dy][x + dx] = edge
    for (x, y) in on:
        px[y][x] = ink


def horizontal(t, rows, words, ink):
    """words: [(text, x)]; glyphs 6 x 14 in rows 1-14."""
    px = blank(t, rows)
    for text, x in words:
        for ch in text:
            stamp(px, bold(ch, 2), x, 1, ink)
            x += 8
    write(t, rows, px)


def vertical(t, rows, text, ink, gap):
    px = blank(t, rows)
    y = 8 + (48 - (7 * len(text) + gap * (len(text) - 1))) // 2
    for ch in text:
        stamp(px, bold(ch), 5, y, ink)
        y += 7 + gap
    corners = {rows[0][0], rows[-1][-1]}
    write(t, rows, px, only={ti for r in rows for ti in r} - corners)


def build(rom):
    t = block(rom)
    px = blank(t, CARD)
    y = 1
    for ch in "DRAW":
        stamp(px, big(ch), 11, y, 1, edge=0xD)
        y += 16
    write(t, CARD, px)
    horizontal(t, H_TENPAI, [("TENPAI", 8)], 9)
    horizontal(t, H_NOTEN, [("NO", 8), ("TEN", 32)], 5)
    vertical(t, V_TENPAI, "TENPAI", 9, 1)
    vertical(t, V_NOTEN, "NOTEN", 5, 3)
    return bytes(t)


def main():
    rom = ROM.read_bytes()
    t = build(rom)
    packed = lz.compress(t)
    assert lz.decompress(packed + b"\0" * 8, 0)[0] == t
    assert DEST + len(packed) <= DEST_END
    lines = ["; generated by tools/mjdraw.py: mahjong drawn-hand cards in English (sys1 #37)", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfxmjdraw.bin\"",
             f"org ${0xC00000 | TABLE + 6 * IDX:06X} : db ${DEST & 0xFF:02X},${DEST >> 8 & 0xFF:02X},${DEST >> 16:02X}"]
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "gfxmjdraw.bin").write_bytes(packed)
    (ROOT / "asm" / "gen" / "mjdraw.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"mjdraw: {len(packed)} bytes at ${DEST:06X}")


if __name__ == "__main__":
    main()
