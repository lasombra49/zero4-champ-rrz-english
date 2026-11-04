"""VS RANKING banners: 0-400/0-1000 ラップ TOP5 -> LAP, 最高速 TOP5 -> SPEED, メドレー TOP5 -> MEDLEY.
    python -X utf8 tools/rankbanner.py [--png OUT]   -> asm/gen/rankbanner.asm (run by build.py)

BG1 4bpp block 0x076E77 = two prebuilt 32x32 maps (0x800 B each) + tiles from $80. Map 0 rows 2-4 = the
"0-400 ラップ TOP5" banner, map 1 rows 2-4 = "0-400 最高速 TOP5", map 1 rows 29-31 = "メドレー TOP5" (the game copies
rows from these, and a "0-1000" prefix piece from map 0 rows 29-31, into the live map). Each word sits in its own
cells (cols 14-18 of rows 2-3; cols 9-15 of rows 29-30 for Medley, after the frame's left 4 px); the bottom
rows (4, 31) only hold the frame. English is drawn on the metal plate in the style of the TOP5 letters: 2 px
strokes, fill colour by row (3 3 3 3 4 6 6 4 7 7 7 7), a light left edge (colour 10) and a dark right/bottom
outline (8). Cells are re-tiled with dedupe from the pool of tiles used only by these words (Medley's ー used
the shared "-" tile $83; it gets its own). VRAM after the block's last tile belongs to another block, so the
set cannot grow."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import z4gfx  # noqa: E402

BLOCK = 0x076E77
PLATE = [9, 13, 11, 12, 11, 11, 12, 13, 14, 13, 14, 14, 13, 12, 11, 11]   # rows 0-15 of a banner row pair
FILL = {4: 3, 5: 3, 6: 3, 7: 3, 8: 4, 9: 6, 10: 6, 11: 4, 12: 7, 13: 7, 14: 7, 15: 7}
LIGHT, DARK, TOP = 10, 8, 4
G = {
    "A": ["..11..", ".1111.", ".1111.", "11..11", "11..11", "11..11", "111111", "111111", "11..11", "11..11",
          "11..11", "11..11"],
    "P": ["11111.", "111111", "11..11", "11..11", "11..11", "111111", "11111.", "11....", "11....", "11....",
          "11....", "11...."],
    "L": ["11...."] * 10 + ["111111", "111111"],
    "S": [".1111.", "111111", "11..11", "11....", "1111..", ".1111.", "..1111", "....11", "11..11", "11..11",
          "111111", ".1111."],
    "E": ["11111", "11111", "11...", "11...", "11...", "1111.", "1111.", "11...", "11...", "11...", "11111",
          "11111"],
    "D": ["11111.", "111111", "11..11", "11..11", "11..11", "11..11", "11..11", "11..11", "11..11", "11..11",
          "111111", "11111."],
    "M": ["11...11", "111.111", "1111111", "11.1.11", "11.1.11", "11...11", "11...11", "11...11", "11...11",
          "11...11", "11...11", "11...11"],
    "Y": ["11..11", "11..11", "11..11", "11..11", "111111", ".1111.", "..11..", "..11..", "..11..", "..11..",
          "..11..", "..11.."],
}
NARROW = {  # SPEED in the 40 px slot, with room on both sides
    "S": [".111.", "11111", "11.11", "11...", "111..", ".111.", "..111", "...11", "11.11", "11.11", "11111", ".111."],
    "P": ["1111.", "11111", "11.11", "11.11", "11.11", "11111", "1111.", "11...", "11...", "11...", "11...", "11..."],
    "E": ["1111", "1111", "11..", "11..", "11..", "111.", "111.", "11..", "11..", "11..", "1111", "1111"],
    "D": ["1111.", "11111", "11.11", "11.11", "11.11", "11.11", "11.11", "11.11", "11.11", "11.11", "11111", "1111."],
    "M": G["M"],
    "L": ["11.."] * 10 + ["1111", "1111"],
    "Y": ["11.11", "11.11", "11.11", "11.11", "11111", ".111.", ".111.", ".111.", ".111.", ".111.", ".111.", ".111."],
}
PLAIN_BOTTOM = 0x097   # a frame-bottom tile with nothing above it: lines 1-7 of every word's bottom-row cell
# (word, map, first row, first col, cells wide, px kept from the original at the left, font). The bottom frame
# row's line 0 holds the dark outline under the letters; the katakana's was left there ("_LAP", user review),
# so it is redrawn from the English. MEDLEY uses the narrow letters: in G it ran into TOP5 (user review).
WORDS = [("LAP", 0, 2, 14, 5, 0, G), ("SPEED", 1, 2, 14, 5, 0, NARROW), ("MEDLEY", 1, 29, 9, 7, 4, NARROW)]


def px4(t, n):
    o = 0x1000 + 32 * (n - 0x80)
    b = t[o:o + 32]
    return [[((b[2 * r] >> (7 - c)) & 1) | (((b[2 * r + 1] >> (7 - c)) & 1) << 1) | (((b[16 + 2 * r] >> (7 - c)) & 1) << 2)
             | (((b[17 + 2 * r] >> (7 - c)) & 1) << 3) for c in range(8)] for r in range(8)]


def enc4(p):
    b = bytearray(32)
    for r in range(8):
        for c in range(8):
            v = p[r][c]
            b[2 * r] |= (v & 1) << (7 - c)
            b[2 * r + 1] |= ((v >> 1) & 1) << (7 - c)
            b[16 + 2 * r] |= ((v >> 2) & 1) << (7 - c)
            b[17 + 2 * r] |= ((v >> 3) & 1) << (7 - c)
    return bytes(b)


def entry(t, mp, r, c):
    o = mp * 0x800 + 2 * (r * 32 + c)
    return t[o] | t[o + 1] << 8


def word_pixels(t, word, mp, r0, c0, n, keep, font):
    w = n * 8
    plain = px4(t, PLAIN_BOTTOM)
    px = [[PLATE[y] for _ in range(w)] for y in range(16)] + [list(plain[y]) * n for y in range(8)]
    for k in range(-(-keep // 8)):        # frame pixels at the left (Medley)
        for half in (0, 1, 2):
            p = px4(t, entry(t, mp, r0 + half, c0 + k) & 0x3FF)
            for y in range(8):
                for x in range(8):
                    if k * 8 + x < keep:
                        px[half * 8 + y][k * 8 + x] = p[y][x]
    core = [[0] * w for _ in range(24)]
    width = sum(len(font[ch][0]) for ch in word) + 2 * (len(word) - 1)
    x = keep + (w - keep - width) // 2
    assert x - 1 >= keep and x + width < w, f"{word} does not fit"
    for ch in word:
        for y, bits in enumerate(font[ch]):
            for i, b in enumerate(bits):
                if b == "1":
                    core[TOP + y][x + i] = 1
        x += len(font[ch][0]) + 2
    for y in range(17):                   # row 16 = the bottom frame row's line 0: only the dark outline
        for x in range(keep if y == 16 else 0, w):
            if core[y][x]:
                px[y][x] = FILL[y]
            elif x + 1 < w and core[y][x + 1]:
                px[y][x] = LIGHT
            elif (x > 0 and core[y][x - 1]) or (y > 0 and core[y - 1][x]) or (x > 0 and y > 0 and core[y - 1][x - 1]):
                px[y][x] = DARK
    return px


def build(rom):
    t = bytearray(z4gfx.decompress(rom, BLOCK)[0])
    ntiles = (len(t) - 0x1000) // 32
    use = {}
    for mp in (0, 1):
        for i in range(1024):
            use.setdefault(entry(t, mp, *divmod(i, 32)) & 0x3FF, set()).add((mp,) + divmod(i, 32))
    cells, want = [], {}
    for word, mp, r0, c0, n, keep, font in WORDS:
        px = word_pixels(t, word, mp, r0, c0, n, keep, font)
        for half in (0, 1, 2):
            for k in range(n):
                cells.append((mp, r0 + half, c0 + k))
                want[cells[-1]] = [row[k * 8:k * 8 + 8] for row in px[half * 8:half * 8 + 8]]
    cellset = set(cells)
    pool = sorted({entry(t, *c) & 0x3FF for c in cells if use[entry(t, *c) & 0x3FF] <= cellset})
    got, free = {enc4(px4(t, PLAIN_BOTTOM)): PLAIN_BOTTOM}, list(pool)
    for c in cells:
        data = enc4(want[c])
        if data in got:
            tile = got[data]
        else:
            assert free, "ranking banners: out of tiles"
            tile = free.pop(0)
            got[data] = tile
            o = 0x1000 + 32 * (tile - 0x80)
            t[o:o + 32] = data
        mp, r, cc = c
        o = mp * 0x800 + 2 * (r * 32 + cc)
        e = entry(t, mp, r, cc)
        t[o], t[o + 1] = tile & 0xFF, (e >> 8) & 0x3C | tile >> 8
    for tile in free:
        o = 0x1000 + 32 * (tile - 0x80)
        t[o:o + 32] = bytes(32)
    assert (len(t) - 0x1000) // 32 == ntiles
    return bytes(t), len(free)


def main(png=None):
    rom = z4gfx.ROM.read_bytes()
    data, spare = build(rom)
    end = z4gfx.decompress(rom, BLOCK)[2]
    new = z4gfx.compress(data, rom[BLOCK:BLOCK + 2])
    assert z4gfx.decompress(new)[0] == data
    assert len(new) <= end - BLOCK, f"ranking block grew: {len(new)} > {end - BLOCK} (relocation not written)"
    cpu = lambda off: ((off >> 15) << 16) | 0x8000 | (off & 0x7FFF)
    lines = [f"; generated by tools/rankbanner.py - ranking banners: block {end - BLOCK} -> {len(new)} B, "
             f"{spare} spare tiles", f"org ${cpu(BLOCK):06X}"]
    lines += ["db " + ",".join(f"${b:02X}" for b in new[i:i + 32]) for i in range(0, len(new), 32)]
    (ROOT / "asm" / "gen" / "rankbanner.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[0][2:])
    if png:
        from PIL import Image
        img = Image.new("RGB", (256, 72))
        for k, (word, mp, r0, c0, n, keep, _) in enumerate(WORDS):
            for rr in range(3):
                for cc in range(c0 - 7, c0 + n + 7):
                    e = entry(data, mp, r0 + rr, cc)
                    p = px4(data, e & 0x3FF)
                    for y in range(8):
                        for x in range(8):
                            v = p[y][x] * 16
                            img.putpixel(((cc - (c0 - 7)) * 8 + x, k * 24 + rr * 8 + y), (v, v, v))
        img.resize((1024, 288), Image.NEAREST).save(png)
        print(png)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None)
