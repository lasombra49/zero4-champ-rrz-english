"""ギャンブルの鬼 (Minigames mode): shop signs in the town picture, in English.

    python3 -X utf8 tools/gamblepics.py [--sheet OUT.png]   -> build/gfxgamblepics.bin + asm/gen/gamblepics.asm

Pictures (handler 08, table $CB:3AA5: tile source in WRAM, map source, ...) come from the $C9 graphics table:
#$2B = picture tiles (lz, to $7E:5000), #$2C = picture maps (lz, to $7E:4000; 14 x 12 words each). The town
(pictures 1 and 4, day and night) takes 96 tiles from $7E:7400 (#$2B tile $120 = VRAM tile 0) and its map from
$7E:43F0. Its signs, redrawn with deduplicated tiles (old sign tiles and the unused slots $55-$5F):
  カーレース (the race track) -> CAR RACE (colour 9 on B, 5 x 7 capitals of tools/luminous.py)
  入口 -> IN; 大三元 (the mahjong parlor's name) -> MAHJONG; パチンコ -> PACHINKO (3 x 5 letters)
  a small vertical sign (two illegible kanji) -> left blank
The ending's noodle shop (pictures 22 / 23: tiles from $7E:A400 = #$2B tile $2A0, map $7E:4930): 商店 -> SHOP,
そば処 三香 -> SOBA MIKA; its wall menu (pictures 20 / 21: $7E:B000 = tile $300, map $7E:4A80): the tags
タヌキ / キツネ -> SOBA / UDON (vertical).
New blocks go to $FB:8000; the table entries point there.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx2  # noqa: E402
import lz  # noqa: E402
import luminous  # noqa: E402
from mgcards import F3  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
TABLE = 0x090000
TILES, MAPS = 0x2B, 0x2C
BASE, SLOTS, MAP_AT, W, H = 0x120, 96, 0x3F0, 14, 12
DEST, DEST_END = 0xFB8000, 0xFC0000
F3 = dict(F3, I=["#", "#", "#", "#", "#"], S=["###", "#..", "###", "..#", "###"],
          B=["##.", "#.#", "##.", "#.#", "##."], D=["##.", "#.#", "#.#", "#.#", "##."])


def entry(rom, idx):
    e = rom[TABLE + 6 * idx:TABLE + 6 * idx + 6]
    return int.from_bytes(e[:3], "little"), int.from_bytes(e[3:], "little")


def tile_px(d, t):
    return [[sum(((d[t * 32 + (p // 2) * 16 + 2 * y + (p & 1)] >> (7 - x)) & 1) << p for p in range(4))
             for x in range(8)] for y in range(8)]


def tile_bytes(px):
    b = bytearray(32)
    for y in range(8):
        for x in range(8):
            for p in range(4):
                if px[y][x] >> p & 1:
                    b[(p // 2) * 16 + 2 * y + (p & 1)] |= 1 << (7 - x)
    return bytes(b)


def fill(cv, x0, y0, x1, y1, old, new):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if cv[(x, y)] in old:
                cv[(x, y)] = new


def text(cv, s, x, y, ink, font):
    for ch in s:
        if ch == " ":
            x += 3
            continue
        g = font[ch]
        for r, line in enumerate(g):
            for k, v in enumerate(line):
                if v == "#":
                    cv[(x + k, y + r)] = ink
        x += len(g[0]) + 1


def signs(cv):
    fill(cv, 2, 26, 53, 38, {9}, 0xB)                    # カーレース
    text(cv, "CAR RACE", 6, 29, 9, luminous.F5)
    fill(cv, 2, 43, 12, 47, {0xB}, 9)                    # 入口 (the white strokes on the dark plate)
    text(cv, "IN", 4, 43, 0xB, F3)
    fill(cv, 34, 49, 38, 66, {0xD}, 0xF)                 # vertical sign: blank paper
    fill(cv, 44, 49, 70, 55, {9}, 0xB)                   # 大三元
    text(cv, "MAHJONG", 44, 50, 9, F3)
    fill(cv, 82, 43, 111, 50, {7}, 5)                    # パチンコ
    text(cv, "PACHINKO", 82, 44, 7, F3)


EDIT = [(c, r) for r in (3, 4) for c in range(0, 7)] + [(0, 5), (1, 5)] + \
       [(c, r) for r in (6, 7, 8) for c in range(4, 9)] + [(c, r) for r in (5, 6) for c in range(10, 14)]


def shop(cv):
    """Pictures 22 / 23, the ending's noodle shop: 商店 -> SHOP, そば処 三香 -> SOBA MIKA."""
    fill(cv, 1, 9, 22, 20, {0xA}, 0xB)
    text(cv, "SHOP", 4, 12, 0xA, F3)
    fill(cv, 33, 34, 86, 46, {0xB}, 9)
    text(cv, "SOBA MIKA", 33, 37, 0xB, luminous.F5)


def menu_tags(cv):
    """Pictures 20 / 21, the shop's wall menu: タヌキ / キツネ (tanuki / kitsune noodles) -> SOBA / UDON."""
    for x0, word in ((8, "SOBA"), (24, "UDON")):
        fill(cv, x0 + 1, 9, x0 + 6, 30, {9}, 0xB)
        for k, ch in enumerate(word):
            text(cv, ch, x0 + 2, 9 + 6 * k, 9, F3)


EDIT_SHOP = [(c, r) for r in (1, 2) for c in range(0, 3)] + [(c, r) for r in (4, 5) for c in range(4, 11)]
EDIT_TAGS = [(c, r) for r in (1, 2, 3) for c in (1, 3)]
PICS = [(BASE, MAP_AT, signs, EDIT), (0x2A0, 0x930, shop, EDIT_SHOP), (0x300, 0xA80, menu_tags, EDIT_TAGS)]


def build(rom):
    (st, dt), (sm, dm) = entry(rom, TILES), entry(rom, MAPS)
    tiles = bytearray(gfx2.decode(rom, st, dt)[1])
    maps = bytearray(gfx2.decode(rom, sm, dm)[1])
    cvs = []
    for base, map_at, fn, edit in PICS:
        cvs.append(picture(tiles, maps, base, map_at, fn, edit))
    return bytes(tiles), bytes(maps), cvs[0]


def picture(tiles, maps, BASE, MAP_AT, signs, EDIT):
    words = list(struct.unpack_from(f"<{W * H}H", maps, MAP_AT))

    def cell(e):
        px = tile_px(tiles, BASE + (e & 0x3FF))
        if e & 0x4000:
            px = [row[::-1] for row in px]
        if e & 0x8000:
            px = px[::-1]
        return px
    cv = {}
    for r in range(H):
        for c in range(W):
            px = cell(words[r * W + c])
            for y in range(8):
                for x in range(8):
                    cv[(8 * c + x, 8 * r + y)] = px[y][x]
    signs(cv)
    keep = {words[r * W + c] & 0x3FF for r in range(H) for c in range(W) if (c, r) not in EDIT}
    used = {w & 0x3FF for w in words}
    # VRAM tile 0 is the BG1 blank around every picture (the town's map never names it): never reuse it
    free = iter(sorted(({words[r * W + c] & 0x3FF for (c, r) in EDIT} - keep) | (set(range(1, SLOTS)) - used)))
    made = {}
    for (c, r) in EDIT:
        b = tile_bytes([[cv[(8 * c + x, 8 * r + y)] for x in range(8)] for y in range(8)])
        if b not in made:
            t = next(free)
            tiles[32 * (BASE + t):32 * (BASE + t) + 32] = b
            made[b] = t
        words[r * W + c] = (words[r * W + c] & 0x3C00) | made[b]
    struct.pack_into(f"<{W * H}H", maps, MAP_AT, *words)
    return cv


def main():
    rom = ROM.read_bytes()
    tiles, maps, cv = build(rom)
    pt, pm = lz.compress(tiles), lz.compress(maps)
    assert lz.decompress(pt + b"\0" * 8, 0)[0] == tiles and lz.decompress(pm + b"\0" * 8, 0)[0] == maps
    assert DEST + len(pt) + len(pm) <= DEST_END
    (ROOT / "build" / "gfxgamblepics.bin").write_bytes(pt + pm)
    lines = ["; generated by tools/gamblepics.py: ギャンブルの鬼 town signs in English ($C9 #$2B tiles, #$2C maps)",
             "hirom", f"org ${DEST:06X} : incbin \"../../build/gfxgamblepics.bin\"",
             f"org ${0xC00000 | TABLE + 6 * TILES:06X} : dl ${DEST:06X}",
             f"org ${0xC00000 | TABLE + 6 * MAPS:06X} : dl ${DEST + len(pt):06X}"]
    (ROOT / "asm" / "gen" / "gamblepics.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if "--sheet" in sys.argv:
        from PIL import Image
        im = Image.new("L", (8 * W, 8 * H))
        for (x, y), v in cv.items():
            im.putpixel((x, y), v * 17)
        im.resize((8 * W * 4, 8 * H * 4), Image.NEAREST).save(sys.argv[sys.argv.index("--sheet") + 1])
    print(f"gamblepics: {len(pt) + len(pm)} bytes at ${DEST:06X}")


if __name__ == "__main__":
    main()
