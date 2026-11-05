"""Roach Panic graphics text in English (D19): HUD words, the "Is this OK?" banner and its Yes / No buttons.
    python -X utf8 tools/roachgfx.py [--png OUT]   -> asm/gen/roachgfx.asm (run by build.py)

Block 0x189656 (4bpp, 512 tiles, 16 per row) holds the minigame's HUD and banners. Each piece is a strip two tile
rows tall (16 px: tiles r*16+c on top, r*16+16+c below):
  HUD glyphs 8x16, ink colour 9: row $10 cols 10-11 新, 12-13 築, 14-15 年; row $12 cols 6-7 残, 8 り, 10-11 匹.
    The HUD prints 新築 for a new house, else 築 NN 年 (built NN years ago), and 残り NN 匹 (NN roaches left), so:
    新 -> NEW, 築 -> blank, 年 -> YRS ("NEW" / "10 YRS"); 残り -> LEFT, 匹 -> blank ("LEFT05").
  Row $0A (128 px): banner これでいいですか？ (ground 8, border 9) -> IS THIS OK?
  Row $0C (96 px): はい highlighted (x 0-39, ground 7) + いいえ (x 40-94, ground 8); row $0E: はい (x 0-42, ground 8)
    + いいえ highlighted (x 43-85, ground 7) -> YES / NO. Ink 9; on the highlight a colour-1 shade, as the original.
MISS! and CLEAR! banners are already English."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import z4gfx  # noqa: E402

BLOCK = 0x189656
# 11-row letters for the HUD (1 px strokes like its digits)
H11 = {
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#.#.#", "#.#.#", "#..##", "#..##", "#...#", "#...#", "#...#"],
    "E": ["####", "#...", "#...", "#...", "###.", "#...", "#...", "#...", "#...", "#...", "####"],
    "W": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "R": ["###.", "#..#", "#..#", "#..#", "###.", "#.#.", "#.#.", "#..#", "#..#", "#..#", "#..#"],
    "S": [".##.", "#..#", "#...", "#...", ".#..", "..#.", "...#", "...#", "...#", "#..#", ".##."],
    "L": ["#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "####"],
    "F": ["####", "#...", "#...", "#...", "###.", "#...", "#...", "#...", "#...", "#...", "#..."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
}
# 9-row letters for the banner and buttons
H9 = {
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "S": [".###.", "#...#", "#....", "#....", ".###.", "....#", "....#", "#...#", ".###."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "H": ["#...#", "#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "##...", "#.#..", "#..#.", "#...#", "#...#"],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", "..#..", ".....", "..#..", "..#.."],
    "Y": ["#...#", "#...#", ".#.#.", ".#.#.", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "E": ["#####", "#....", "#....", "#....", "####.", "#....", "#....", "#....", "#####"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#.#.#", "#.#.#", "#..##", "#..##", "#...#"],
}
INK = 9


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


def strip_get(d, row, c0, n):
    return [sum((get4(d, (row + (y >> 3)) * 16 + c0 + c)[y & 7] for c in range(n)), []) for y in range(16)]


def strip_put(d, row, c0, px):
    for c in range(len(px[0]) // 8):
        for half in (0, 1):
            put4(d, (row + half) * 16 + c0 + c, [r[c * 8:c * 8 + 8] for r in px[half * 8:half * 8 + 8]])


def text_w(font, s):
    return sum(len(font[ch][0]) if ch != " " else 3 for ch in s) + len(s) - 1


def draw(px, font, s, x, y0, ink=INK, shade=None):
    for ch in s:
        if ch == " ":
            x += 4
            continue
        g = font[ch]
        for gy, row in enumerate(g):
            for gx, c in enumerate(row):
                if c == "#":
                    px[y0 + gy][x + gx] = ink
                    if shade is not None and px[y0 + gy][x + gx + 1] not in (ink,) and (gx + 1 >= len(row) or row[gx + 1] != "#"):
                        px[y0 + gy][x + gx + 1] = shade
        x += len(g[0]) + 1


def hud(d):
    px = strip_get(d, 0x10, 10, 6)                     # 新 築 年
    for y in range(16):
        px[y] = [0] * 48
    draw(px, H11, "NEW", 0, 5)                        # 新 (16 px); 築 (next 16 px) blank
    draw(px, H11, "YRS", 33, 5)                       # 年 (its cell follows the digits directly: 1 px lead-in)
    strip_put(d, 0x10, 10, px)
    px = strip_get(d, 0x12, 6, 6)                      # 残 り (blank) 匹
    for y in range(16):
        px[y] = [0] * 48
    assert text_w(H11, "LEFT") <= 23
    draw(px, H11, "LEFT", 0, 5)
    strip_put(d, 0x12, 6, px)


def refill(px, x0, x1, ground, rows=range(3, 15)):
    for y in rows:
        for x in range(x0, x1 + 1):
            px[y][x] = ground


def banners(d):
    px = strip_get(d, 0x0A, 0, 16)
    refill(px, 1, 127, 8, range(3, 15))
    s = "IS THIS OK?"
    draw(px, H9, s, 64 - text_w(H9, s) // 2, 4)
    strip_put(d, 0x0A, 0, px)
    for row, parts in ((0x0C, [(0, 39, 7, "YES"), (40, 94, 8, "NO")]),
                       (0x0E, [(0, 42, 8, "YES"), (43, 85, 7, "NO"), (86, 94, 8, None)])):
        px = strip_get(d, row, 0, 12)
        for x0, x1, ground, word in parts:
            refill(px, x0, x1, ground)
            if word:
                draw(px, H9, word, (x0 + x1 + 1) // 2 - text_w(H9, word) // 2, 4,
                     shade=1 if ground == 7 else None)
        strip_put(d, row, 0, px)


def build(rom):
    d = bytearray(z4gfx.decompress(rom, BLOCK)[0])
    assert len(d) == 0x4000
    hud(d)
    banners(d)
    return bytes(d)


def main(png=None):
    rom = z4gfx.ROM.read_bytes()
    data = build(rom)
    end = z4gfx.decompress(rom, BLOCK)[2]
    new = z4gfx.compress(data, rom[BLOCK:BLOCK + 2])
    assert z4gfx.decompress(new)[0] == data
    assert len(new) <= end - BLOCK, f"roach graphics block grew: {len(new)} > {end - BLOCK} (relocation not written)"
    cpu = lambda off: ((off >> 15) << 16) | 0x8000 | (off & 0x7FFF)
    lines = [f"; generated by tools/roachgfx.py - Roach Panic HUD / banners: block {end - BLOCK} -> {len(new)} B",
             f"org ${cpu(BLOCK):06X}"]
    lines += ["db " + ",".join(f"${b:02X}" for b in new[i:i + 32]) for i in range(0, len(new), 32)]
    (ROOT / "asm" / "gen" / "roachgfx.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[0][2:])
    if png:
        from PIL import Image
        pal = {0: (0, 0, 60), 1: (20, 20, 20), 7: (230, 120, 120), 8: (140, 140, 160), 9: (255, 255, 255),
               10: (200, 200, 200)}
        img = Image.new("RGB", (128, 16 * 5 + 8))
        for k, (row, c0, n) in enumerate(((0x10, 0, 16), (0x12, 0, 16), (0x0A, 0, 16), (0x0C, 0, 12), (0x0E, 0, 12))):
            px = strip_get(bytearray(data), row, c0, n)
            for y in range(16):
                for x in range(8 * n):
                    img.putpixel((x, k * 18 + y), pal.get(px[y][x], (px[y][x] * 16,) * 3))
        img.resize((512, img.height * 4), Image.NEAREST).save(png)
        print(png)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None)
