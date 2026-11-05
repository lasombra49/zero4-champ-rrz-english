"""Tank Battle title logo 戦車対戦 -> TANK BATTLE (D18).
    python -X utf8 tools/tanklogo.py [--png OUT]   -> asm/gen/tanklogo.asm (run by build.py)

The logo is 32x32 sprites in an arch (x 64/96/128/160, y 19/11/11/19 at rest; palette 3) with tiles $1C8 戦,
$180 車, $184 対, $1CC 戦 in the minigame's 4bpp sprite block 0x1CB0F6 (16 KB at OBJ tile 0, 16 tiles per row);
the outer 戦 are 32x64, with $188 / $18C stacked 32 px above. It bounces in, keeping those offsets. Each
kanji is a stone block letter: striped silver face (colours 11-15), dark purple extrusion (2-9), outline 1.
English: "TANK BATTLE" drawn once in screen coordinates (one line with a 2 px arch, inside the rows all four
sprites cover) and cut into the four sprites at their positions, so letters may straddle sprite edges.
Letters 9x18 with 3 px strokes (drawn here from rectangles and polygons, no font file), a 2 px extrusion
down-right, the same colours."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import z4gfx  # noqa: E402

BLOCK = 0x1CB0F6
SPRITES = [(0x1C8, "TA"), (0x180, "NK"), (0x184, "BAT"), (0x1CC, "TLE")]   # left to right on screen
TOPS = (0x188, 0x18C)     # top halves of the outer 戦 (32 px above $1C8 / $1CC): cleared
# 16x16 sprites $168 $16A $16C $16E at x 96-144, 16 px above 車 / 対 while the logo bounces: cleared
SMALL_TOPS = [t + r for t in range(0x168, 0x170) for r in (0, 16)]
W, H, ADV, EXT = 9, 18, 10, 2
STRIPES = [15, 14, 13, 12, 13, 14, 15, 11]    # face colour by diagonal band
# glyph strokes in a 9x18 box: ("r", x0, y0, x1, y1) inclusive rectangle, ("p", [(x, y), ...]) polygon
GLYPHS = {
    "T": [("r", 0, 0, 8, 2), ("r", 3, 0, 5, 17)],
    "A": [("r", 1, 0, 7, 2), ("r", 0, 1, 2, 17), ("r", 6, 1, 8, 17), ("r", 0, 8, 8, 10)],
    "N": [("r", 0, 0, 2, 17), ("r", 6, 0, 8, 17), ("p", [(0, 0), (2.6, 0), (8, 16.5), (5.4, 17)])],
    "K": [("r", 0, 0, 2, 17), ("p", [(5.5, 0), (8.4, 0), (3.6, 9.2), (1.2, 9.2)]),
          ("p", [(1.2, 7.8), (3.6, 7.8), (8.4, 17.4), (5.5, 17.4)])],
    "B": [("r", 0, 0, 2, 17), ("r", 0, 0, 6, 2), ("r", 0, 8, 6, 10), ("r", 0, 15, 6, 17),
          ("r", 6, 1, 8, 8), ("r", 6, 10, 8, 16)],
    "L": [("r", 0, 0, 2, 17), ("r", 0, 15, 8, 17)],
    "E": [("r", 0, 0, 2, 17), ("r", 0, 0, 8, 2), ("r", 0, 8, 7, 10), ("r", 0, 15, 8, 17)],
}


def glyph_mask(ch):
    from PIL import Image, ImageDraw
    img = Image.new("1", (W, H), 0)
    dr = ImageDraw.Draw(img)
    for s in GLYPHS[ch]:
        if s[0] == "r":
            dr.rectangle(s[1:], fill=1)
        else:
            dr.polygon(s[1], fill=1)
    return [[img.getpixel((x, y)) for x in range(W)] for y in range(H)]


def screen_pixels():
    """The whole logo in screen coordinates: rows 0-63 = screen y 0-63, columns 0-127 = screen x 64-191."""
    text, space = "TANK BATTLE", 5
    width = sum(space if c == " " else ADV for c in text) - 1 + EXT
    x = (128 - width) // 2
    face = [[0] * 128 for _ in range(64)]
    for ch in text:
        if ch == " ":
            x += space
            continue
        xc = x + W / 2 - 64
        top = 22 - round(2 * (1 - (xc / 64) ** 2))     # gentle arch, inside the rows every sprite covers (19-42)
        g = glyph_mask(ch)
        for y in range(H):
            for gx in range(W):
                if g[y][gx]:
                    face[top + y][x + gx] = 1
        x += ADV
    px = [[0] * 128 for _ in range(64)]
    for y in range(64):
        for x in range(128):
            if face[y][x]:
                px[y][x] = STRIPES[((x + y) // 2) % len(STRIPES)]
    for d in range(EXT, 0, -1):          # extrusion: darker further back
        for y in range(64):
            for x in range(128):
                if px[y][x] == 0 and face[y - d][x - d]:
                    px[y][x] = 4 if d == 1 else 3
    for y in range(1, 63):               # outline
        for x in range(1, 127):
            if px[y][x] == 0 and any(px[y + dy][x + dx] > 1 for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                px[y][x] = 1
    return px


SPRITE_Y = [19, 11, 11, 19]


def sprite_pixels(k):
    px = screen_pixels()
    rows = [px[SPRITE_Y[k] + y][32 * k:32 * k + 32] for y in range(32)]
    ink = [y for y in range(64) if any(px[y])]
    assert all(SPRITE_Y[j] <= min(ink) and max(ink) < SPRITE_Y[j] + 32 for j in range(4)), "logo leaves a sprite"
    return rows


ICON0 = 0x100             # power-up icons, 16x16 each: tiles ICON0 + 2i (+1, +16, +17)
TINY = {"L": ["#..", "#..", "#..", "#..", "###"], "O": ["###", "#.#", "#.#", "#.#", "###"],
        "M": ["#.#", "###", "###", "#.#", "#.#"], "I": ["###", ".#.", ".#.", ".#.", "###"],
        "D": ["##.", "#.#", "#.#", "#.#", "##."], "H": ["#.#", "#.#", "###", "#.#", "#.#"]}
LABELS = {0: "LO", 1: "MID", 2: "HI"}   # icons 0-2: 小 中 大 over LIFE (icon 3 is FULL LIFE)
RAPID, POWER = 7, 5      # 連 (rapid fire) becomes an R drawn from the P (power up) icon


def get4(d, t):
    o = t * 32
    return [[((d[o + 2 * y] >> (7 - x)) & 1) | (((d[o + 2 * y + 1] >> (7 - x)) & 1) << 1)
             | (((d[o + 16 + 2 * y] >> (7 - x)) & 1) << 2) | (((d[o + 17 + 2 * y] >> (7 - x)) & 1) << 3)
             for x in range(8)] for y in range(8)]


def icon_get(d, i):
    b = ICON0 + 2 * i
    return [get4(d, b + 16 * (y // 8))[y % 8] + get4(d, b + 16 * (y // 8) + 1)[y % 8] for y in range(16)]


def icon_put(d, i, px):
    b = ICON0 + 2 * i
    for ty in range(2):
        for tx in range(2):
            put4(d, b + 16 * ty + tx, [row[tx * 8:tx * 8 + 8] for row in px[ty * 8:ty * 8 + 8]])


def ground(px, y0, y1):
    """Refill rows y0-y1 (cols 1-14) with the metal stripes: they run along the anti-diagonal, so copy from row 1
    (up-right) or row 14 (down-left) along it; both rows are clean on every icon."""
    src = [row[:] for row in px]
    for y in range(y0, y1 + 1):
        for x in range(1, 15):
            if x + (y - 1) <= 14:
                px[y][x] = src[1][x + (y - 1)]
            else:
                px[y][x] = src[14][x - (14 - y)]


def icons(d):
    for i, word in LABELS.items():
        px = icon_get(d, i)
        ground(px, 2, 7)
        w = sum(len(TINY[c][0]) for c in word) + len(word) - 1
        x = (16 - w) // 2
        for c in word:
            for gy, row in enumerate(TINY[c]):
                for gx, ch in enumerate(row):
                    if ch == "#":
                        px[3 + gy][x + gx] = 6
            x += len(TINY[c][0]) + 1
        icon_put(d, i, px)
    p, r = icon_get(d, POWER), icon_get(d, RAPID)
    ground(r, 2, 13)
    for y in range(2, 13):
        for x in range(1, 15):
            if p[y][x] in (6, 7):
                r[y][x] = p[y][x]
    for y, (x0, x1) in zip(range(8, 13), [(7, 9), (8, 10), (9, 11), (9, 11), (10, 12)]):   # the leg
        for x in range(x0, x1 + 1):
            r[y][x] = 6
        r[y][x1 + 1] = 7
    icon_put(d, RAPID, r)


def put4(d, t, px8):
    o = t * 32
    for y in range(8):
        for plane in range(4):
            d[o + (plane >> 1) * 16 + 2 * y + (plane & 1)] = sum(((px8[y][x] >> plane) & 1) << (7 - x)
                                                                 for x in range(8))


def build(rom):
    d = bytearray(z4gfx.decompress(rom, BLOCK)[0])
    assert len(d) == 0x4000
    for k, (base, group) in enumerate(SPRITES):
        px = sprite_pixels(k)
        for ty in range(4):
            for tx in range(4):
                put4(d, base + ty * 16 + tx, [row[tx * 8:tx * 8 + 8] for row in px[ty * 8:ty * 8 + 8]])
    for base in TOPS:   # the outer 戦 are 32x64: these sprites sit right above $1C8 / $1CC, always
        for ty in range(4):
            for tx in range(4):
                put4(d, base + ty * 16 + tx, [[0] * 8 for _ in range(8)])
    for t in SMALL_TOPS:
        put4(d, t, [[0] * 8 for _ in range(8)])
    icons(d)
    return bytes(d)


def main(png=None):
    rom = z4gfx.ROM.read_bytes()
    data = build(rom)
    end = z4gfx.decompress(rom, BLOCK)[2]
    new = z4gfx.compress(data, rom[BLOCK:BLOCK + 2])
    assert z4gfx.decompress(new)[0] == data
    assert len(new) <= end - BLOCK, f"tank sprite block grew: {len(new)} > {end - BLOCK} (relocation not written)"
    cpu = lambda off: ((off >> 15) << 16) | 0x8000 | (off & 0x7FFF)
    lines = [f"; generated by tools/tanklogo.py - Tank Battle logo: block {end - BLOCK} -> {len(new)} B",
             f"org ${cpu(BLOCK):06X}"]
    lines += ["db " + ",".join(f"${b:02X}" for b in new[i:i + 32]) for i in range(0, len(new), 32)]
    (ROOT / "asm" / "gen" / "tanklogo.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[0][2:])
    if png:
        from PIL import Image
        grey = {0: (20, 30, 50)}
        img = Image.new("RGB", (160, 48), (20, 30, 50))
        for k in range(4):   # each sprite at its screen position (y relative to 11)
            px = sprite_pixels(k)
            for y in range(32):
                for x in range(32):
                    v = px[y][x]
                    if v:
                        c = 60 + v * 12 if v >= 11 else 30 + v * 12
                        img.putpixel((16 + 32 * k + x, SPRITE_Y[k] - 11 + y), (c, c, c + 10))
        img.resize((640, 192), Image.NEAREST).save(png)
        print(png)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None)
