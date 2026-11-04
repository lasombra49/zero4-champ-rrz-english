"""Roach Panic title logo: ゴキブリ over PANIC -> ROACH over PANIC (D19).
    python -X utf8 tools/roachlogo.py [--png OUT]   -> asm/gen/roachlogo.asm (run by build.py)

The title is BG1 (palette 7; tiles at VRAM byte $4000 = block 0x18E366 offset 0, tile n at n*32). The katakana
fill map rows 3-9 (cols 7-23) on a black panel (colour 1); PANIC is rows 10-17. Rows 5-8, cols 10-22 use tiles
found nowhere else, so ROACH is painted there (5 px strokes, one colour per letter like the katakana: blue 2,
red 7, yellow 3, green 5, purple 6; dark shadow 9 offset 2 px). Every other tile of rows 3-9 has its katakana
erased to the panel colour (0 stays transparent), except $037 (two shadow pixels, shared with PANIC).
The map positions come from the title's tilemap (read from a VRAM dump once; they are fixed in TILEMAP below)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import z4gfx  # noqa: E402

BLOCK = 0x18E366
# title BG1 tile numbers, map rows 3-9 x cols 7-23 (0 = empty cell), from VRAM at the title screen
TILEMAP = {
    3: {8: 0x001, 10: 0x002, 11: 0x003, 12: 0x004},
    4: {8: 0x005, 9: 0x006, 10: 0x007, 11: 0x008, 12: 0x009, 13: 0x00A, 14: 0x00B, 17: 0x05E, 18: 0x05F,
        19: 0x037},
    5: {8: 0x005, 9: 0x00C, 10: 0x00D, 11: 0x00E, 12: 0x00F, 13: 0x010, 14: 0x011, 15: 0x012, 16: 0x060,
        17: 0x061, 18: 0x062, 19: 0x063, 20: 0x064, 21: 0x065, 22: 0x066},
    6: {8: 0x013, 9: 0x014, 10: 0x015, 11: 0x016, 12: 0x017, 13: 0x018, 14: 0x019, 15: 0x01A, 16: 0x067,
        17: 0x068, 18: 0x069, 19: 0x06A, 20: 0x06B, 21: 0x06C, 22: 0x06D, 23: 0x06E},
    7: {7: 0x01B, 8: 0x01C, 9: 0x01D, 10: 0x01E, 11: 0x01F, 12: 0x020, 13: 0x021, 14: 0x022, 15: 0x023,
        16: 0x06F, 17: 0x070, 18: 0x071, 19: 0x072, 20: 0x073, 21: 0x074, 22: 0x075, 23: 0x076},
    8: {7: 0x024, 8: 0x00C, 9: 0x025, 10: 0x026, 11: 0x027, 12: 0x028, 13: 0x029, 14: 0x02A, 15: 0x02B,
        16: 0x077, 17: 0x078, 18: 0x079, 19: 0x07A, 20: 0x07B, 21: 0x07C, 22: 0x07D, 23: 0x01B},   # 23: flipped
    9: {7: 0x02C, 8: 0x02D, 9: 0x02E, 10: 0x02F, 11: 0x030, 13: 0x031, 14: 0x032, 15: 0x033, 16: 0x07E,
        17: 0x07F, 18: 0x080, 19: 0x081, 20: 0x082, 21: 0x083, 22: 0x084},
}
KEEP = {0x037}
# PANIC's top rows (map rows 10-13, cols 8-22, from the same VRAM dump; no flips). Rows 10-11 also hold the
# katakana's dark shadows and outlines, which floated above PANIC once the katakana went (user review): every
# non-zero pixel there that is not connected to a PANIC letter face is erased (strays()).
PANIC_MAP = {
    10: {9: 0x034, 10: 0x035, 11: 0x036, 12: 0x037, 13: 0x038, 14: 0x039, 15: 0x03A, 16: 0x085, 17: 0x086,
         18: 0x087, 19: 0x088, 20: 0x089, 21: 0x08A, 22: 0x08B},
    11: {8: 0x03B, 9: 0x03C, 10: 0x03D, 11: 0x03D, 12: 0x03E, 13: 0x03F, 14: 0x040, 15: 0x041, 16: 0x08C,
         17: 0x08D, 18: 0x08E, 19: 0x08F, 20: 0x090, 21: 0x091, 22: 0x092},
    12: {8: 0x042, 9: 0x03D, 10: 0x043, 11: 0x044, 12: 0x045, 13: 0x046, 14: 0x047, 15: 0x048, 16: 0x093,
         17: 0x094, 18: 0x095, 19: 0x096, 20: 0x03D, 21: 0x03D, 22: 0x097},
    13: {8: 0x049, 9: 0x04A, 10: 0x04B, 11: 0x04C, 12: 0x04D, 13: 0x04E, 14: 0x04F, 15: 0x050, 16: 0x098,
         17: 0x099, 18: 0x09A, 19: 0x03D, 20: 0x09B, 21: 0x09C, 22: 0x09D},
}
FACES = {3, 4, 5, 6}     # PANIC's letter faces: yellow, pink, green, purple
STRAY_TOP = 3            # PANIC's highest pixel (P's peak) is row 10 line 3; lines 0-2 are all katakana shadow
# row 10 (PANIC's top row) still holds the tails of ブ (red 7/12) and リ (green 5/14): clear just those colours
TAILS = {0x085: {7, 12}, 0x087: {5, 14}, 0x088: {5, 14}, 0x089: {5, 14}}
PAINT_ROWS, PAINT_COLS = range(5, 9), range(10, 23)
LETTERS = [("R", 2), ("O", 7), ("A", 3), ("C", 5), ("H", 6)]
LW, LH, GAP, SH = 18, 28, 2, 2
SHAPES = {   # rectangles (x0, y0, x1, y1) inclusive, polygons as lists of points, in an 18x28 box
    "R": [(0, 0, 4, 27), (0, 0, 14, 4), (13, 2, 17, 12), (0, 11, 14, 15), [(7, 14), (12, 14), (18, 28), (13, 28)]],
    "O": [(0, 3, 4, 24), (13, 3, 17, 24), (3, 0, 14, 4), (3, 23, 14, 27), (1, 1, 3, 3), (14, 1, 16, 3),
          (1, 24, 3, 26), (14, 24, 16, 26)],
    "A": [(0, 4, 4, 27), (13, 4, 17, 27), (3, 0, 14, 4), (1, 1, 3, 4), (14, 1, 16, 4), (0, 13, 17, 17)],
    "C": [(0, 3, 4, 24), (3, 0, 17, 4), (3, 23, 17, 27), (1, 1, 3, 3), (1, 24, 3, 26)],
    "H": [(0, 0, 4, 27), (13, 0, 17, 27), (0, 11, 17, 15)],
}


def get4(d, t):
    o = t * 32
    return [[((d[o + 2 * y] >> (7 - x)) & 1) | (((d[o + 2 * y + 1] >> (7 - x)) & 1) << 1)
             | (((d[o + 16 + 2 * y] >> (7 - x)) & 1) << 2) | (((d[o + 17 + 2 * y] >> (7 - x)) & 1) << 3)
             for x in range(8)] for y in range(8)]


def put4(d, t, px8):
    o = t * 32
    for y in range(8):
        for plane in range(4):
            d[o + (plane >> 1) * 16 + 2 * y + (plane & 1)] = sum(((px8[y][x] >> plane) & 1) << (7 - x)
                                                                 for x in range(8))


def letter_mask(ch):
    from PIL import Image, ImageDraw
    img = Image.new("1", (LW, LH), 0)
    dr = ImageDraw.Draw(img)
    for s in SHAPES[ch]:
        if isinstance(s, list):
            dr.polygon(s, fill=1)
        else:
            dr.rectangle(s, fill=1)
    return [[img.getpixel((x, y)) for x in range(LW)] for y in range(LH)]


def paint_pixels():
    """ROACH in the paint area: (rows*8) x (cols*8) colour indices, 1 = panel."""
    w, h = len(PAINT_COLS) * 8, len(PAINT_ROWS) * 8
    px = [[0] * w for _ in range(h)]
    total = len(LETTERS) * LW + (len(LETTERS) - 1) * GAP + SH
    x0, y0 = 0, (h - LH - SH) // 2     # flush left: the area (x 80-183) sits right of the screen centre, so this
                                        # centres ROACH on the screen (x 128; PANIC 125.5) (user review)
    masks = [letter_mask(ch) for ch, _ in LETTERS]
    for k, (ch, col) in enumerate(LETTERS):            # shadows first, then faces
        for y in range(LH):
            for x in range(LW):
                if masks[k][y][x]:
                    px[y0 + y + SH][x0 + k * (LW + GAP) + x + SH] = 9
    for k, (ch, col) in enumerate(LETTERS):
        for y in range(LH):
            for x in range(LW):
                if masks[k][y][x]:
                    px[y0 + y][x0 + k * (LW + GAP) + x] = col
    return px


def strays(d):
    """Erase the katakana shadow left in PANIC's top rows: flood from the letter faces (rows 12-13) through
    non-zero pixels (8-connected, never above line STRAY_TOP of row 10); clear what rows 10-11 hold outside it."""
    c0, w = 8, 15 * 8
    px = [[0] * w for _ in range(32)]
    for r, cells in PANIC_MAP.items():
        for c, t in cells.items():
            p = get4(d, t)
            for y in range(8):
                px[(r - 10) * 8 + y][(c - c0) * 8:(c - c0) * 8 + 8] = p[y]
    keep = {(y, x) for y in range(16, 32) for x in range(w) if px[y][x] in FACES}
    todo = list(keep)
    while todo:
        y, x = todo.pop()
        for yy in (y - 1, y, y + 1):
            for xx in (x - 1, x, x + 1):
                if STRAY_TOP <= yy < 32 and 0 <= xx < w and px[yy][xx] and (yy, xx) not in keep:
                    keep.add((yy, xx))
                    todo.append((yy, xx))
    uses = {}
    for cells in PANIC_MAP.values():
        for t in cells.values():
            uses[t] = uses.get(t, 0) + 1
    for r in (10, 11):
        for c, t in PANIC_MAP[r].items():
            p = get4(d, t)
            hit = False
            for y in range(8):
                for x in range(8):
                    if p[y][x] and ((r - 10) * 8 + y, (c - c0) * 8 + x) not in keep:
                        p[y][x], hit = 0, True
            if hit:
                assert uses[t] == 1 and t not in KEEP, f"stray pixels in shared tile ${t:03X}"
                put4(d, t, p)


def build(rom):
    d = bytearray(z4gfx.decompress(rom, BLOCK)[0])
    seen = {}
    for r, cells in TILEMAP.items():
        for c, t in cells.items():
            seen.setdefault(t, []).append((r, c))
    painted = {t for r in PAINT_ROWS for c in PAINT_COLS for t in [TILEMAP[r].get(c)] if t}
    assert all(len(seen[t]) == 1 for t in painted), "a painted tile is used twice"
    assert all(TILEMAP[r].get(c) for r in PAINT_ROWS for c in PAINT_COLS), "paint area has an empty cell"
    for t in seen:                                   # erase the katakana everywhere in rows 3-9
        if t in KEEP or t in painted:
            continue
        px = get4(d, t)
        put4(d, t, [[0] * 8 for _ in range(8)])
    for t, cols in TAILS.items():
        put4(d, t, [[0 if v in cols else v for v in row] for row in get4(d, t)])
    strays(d)
    px = paint_pixels()
    for i, r in enumerate(PAINT_ROWS):
        for j, c in enumerate(PAINT_COLS):
            put4(d, TILEMAP[r][c], [row[j * 8:j * 8 + 8] for row in px[i * 8:i * 8 + 8]])
    return bytes(d)


def main(png=None):
    rom = z4gfx.ROM.read_bytes()
    data = build(rom)
    end = z4gfx.decompress(rom, BLOCK)[2]
    new = z4gfx.compress(data, rom[BLOCK:BLOCK + 2])
    assert z4gfx.decompress(new)[0] == data
    assert len(new) <= end - BLOCK, f"roach title block grew: {len(new)} > {end - BLOCK} (relocation not written)"
    cpu = lambda off: ((off >> 15) << 16) | 0x8000 | (off & 0x7FFF)
    lines = [f"; generated by tools/roachlogo.py - Roach Panic title ROACH: block {end - BLOCK} -> {len(new)} B",
             f"org ${cpu(BLOCK):06X}"]
    lines += ["db " + ",".join(f"${b:02X}" for b in new[i:i + 32]) for i in range(0, len(new), 32)]
    (ROOT / "asm" / "gen" / "roachlogo.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[0][2:])
    if png:
        from PIL import Image
        pal = [(0, 0, 128), (48, 0, 0), (48, 104, 248), (248, 216, 0), (248, 72, 184), (24, 248, 0),
               (120, 40, 216), (248, 24, 0), (24, 40, 160), (48, 48, 56), (64, 40, 120), (152, 80, 0),
               (128, 24, 0), (16, 48, 0), (24, 104, 0), (248, 248, 248)]
        img = Image.new("RGB", (32 * 8, 8 * 8), pal[0])
        for r, cells in TILEMAP.items():
            for c, t in cells.items():
                p = get4(data, t)
                for y in range(8):
                    for x in range(8):
                        img.putpixel((c * 8 + x, (r - 2) * 8 + y), pal[p[y][x]])
        img.resize((1024, 256), Image.NEAREST).save(png)
        print(png)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None)
