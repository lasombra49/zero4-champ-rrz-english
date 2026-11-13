"""Minigames mode: the select screen's game cards with Japanese logos, in English.

    python3 -X utf8 tools/mgcards.py [--sheet OUT.png]   -> build/gfxmgcards.bin + asm/gen/mgcards.asm (build.py)

The select screen is BG1: tiles sys1 #66 (lz, VRAM $0000, 289 tiles; $121-$27F free on that screen) and map
sys1 #67 (lz, VRAM $2800). Cards are 8 x 7 cells: pachinko (cols 2-9, rows 18-24, palette 4), ギャンブルの鬼
(cols 12-19, palette 5), 八連荘 (cols 22-29, palette 6). Redrawn cards get deduplicated new tiles:
  gambling   GAMBLING / DEMON: tools/art/gamble_title.png (the minigame's own new title) scaled to the card,
             greys 8 (ink) to E (paper)
  mahjong    麻雀伝説 / 八連荘 / パーレンチャン -> MAHJONG / PAARENCHAN in a 3 x 5 pixel font on the card's sky
  pachinko   the neon sign ラッキーパーラー -> LUCKY / PARLOR (bright F, shadow 3) on its stripes
"""
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx2  # noqa: E402
import lz  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
ART = ROOT / "tools" / "art" / "gamble_title.png"
TABLE = 0x050000
TILES, MAP = 66, 67
FREE = 0x121, 0x280
DEST, DEST_END = 0xFA8000, 0xFB0000
F3 = {"A": ["###", "#.#", "###", "#.#", "#.#"], "C": ["###", "#..", "#..", "#..", "###"],
      "E": ["###", "#..", "##.", "#..", "###"], "G": ["###", "#..", "#.#", "#.#", "###"],
      "H": ["#.#", "#.#", "###", "#.#", "#.#"], "J": ["..#", "..#", "..#", "#.#", "###"],
      "K": ["#.#", "#.#", "##.", "#.#", "#.#"], "L": ["#..", "#..", "#..", "#..", "###"],
      "M": ["#.#", "###", "###", "#.#", "#.#"], "N": ["##.", "#.#", "#.#", "#.#", "#.#"],
      "O": ["###", "#.#", "#.#", "#.#", "###"], "P": ["###", "#.#", "###", "#..", "#.."],
      "R": ["##.", "#.#", "##.", "#.#", "#.#"], "U": ["#.#", "#.#", "#.#", "#.#", "###"],
      "Y": ["#.#", "#.#", "###", ".#.", ".#."]}


def entry(rom, idx):
    o = TABLE + 6 * idx
    return 0xC00000 | (rom[o + 2] & 0x3F) << 16 | rom[o + 1] << 8 | rom[o], rom[o + 5], rom[o + 4]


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


def text3(canvas, text, cx, y0, ink, shadow=None):
    w = 4 * len(text) - 1
    x = cx - w // 2
    pts = set()
    for ch in text:
        if ch != " ":
            for r, line in enumerate(F3[ch]):
                for c, v in enumerate(line):
                    if v == "#":
                        pts.add((x + c, y0 + r))
        x += 4
    if shadow is not None:
        for (a, b) in pts:
            if (a + 1, b + 1) not in pts and (a + 1, b + 1) in canvas:
                canvas[(a + 1, b + 1)] = shadow
    for p in pts:
        canvas[p] = ink


def gambling(canvas, x0, y0):
    from PIL import Image
    art = Image.open(ART).convert("L").crop((0, 24, 256, 176)).resize((64, 38), Image.LANCZOS)
    for y in range(56):
        for x in range(64):
            canvas[(x0 + x, y0 + y)] = 0xE
    for y in range(38):
        for x in range(64):
            cov = 255 - art.getpixel((x, y))
            canvas[(x0 + x, y0 + 9 + y)] = 0xE - round(cov * 6 / 255)


def mahjong(canvas, x0, y0):
    box = [(x, y) for y in range(y0 + 14, y0 + 38) for x in range(x0 + 14, x0 + 48)]
    sky = Counter(canvas[p] for p in box).most_common(1)[0][0]
    for p in box:
        canvas[p] = sky
    text3(canvas, "MAHJONG", x0 + 31, y0 + 17, 2)
    text3(canvas, "PAARENCHAN", x0 + 31, y0 + 26, 2)


def pachinko(canvas, x0, y0):
    for y in range(y0 + 7, y0 + 19):                    # the sign's text rows: restore the stripes
        row = [canvas[(x, y)] for x in range(x0 + 10, x0 + 54)]
        base = Counter(v for v in row if v not in (0xF, 3, 5)).most_common(1)
        base = base[0][0] if base else 1
        for x in range(x0 + 10, x0 + 54):
            if canvas[(x, y)] in (0xF, 3, 5):
                canvas[(x, y)] = base
    text3(canvas, "LUCKY", x0 + 32, y0 + 7, 0xF, 3)
    text3(canvas, "PARLOR", x0 + 32, y0 + 13, 0xF, 3)


CARDS = [(2, pachinko), (12, gambling), (22, mahjong)]
ROWS = (18, 25)


def build(rom):
    st, ft, vt = entry(rom, TILES)
    sm, fm, vm = entry(rom, MAP)
    tiles = bytearray(gfx2.sys1_decode(rom, st, ft, vt)[1])
    words = list(struct.unpack("<960H", gfx2.sys1_decode(rom, sm, fm, vm)[1]))
    assert len(tiles) // 32 == FREE[0]
    canvas = {}
    for c0, fn in CARDS:
        for r in range(*ROWS):
            for c in range(c0, c0 + 8):
                e = words[r * 32 + c]
                px = tile_px(tiles, e & 0x3FF)
                if e & 0x4000:
                    px = [row[::-1] for row in px]
                if e & 0x8000:
                    px = px[::-1]
                for y in range(8):
                    for x in range(8):
                        canvas[(8 * c + x, 8 * r + y)] = px[y][x]
        fn(canvas, 8 * c0, 8 * ROWS[0])
    made, nxt = {}, FREE[0]
    for c0, fn in CARDS:
        for r in range(*ROWS):
            for c in range(c0, c0 + 8):
                b = tile_bytes([[canvas[(8 * c + x, 8 * r + y)] for x in range(8)] for y in range(8)])
                if b not in made:
                    made[b] = nxt
                    tiles += b
                    nxt += 1
                words[r * 32 + c] = (words[r * 32 + c] & 0x3C00 & ~0xC000) | made[b]
    assert nxt <= FREE[1]
    return bytes(tiles), struct.pack("<960H", *words), canvas


def main():
    rom = ROM.read_bytes()
    tiles, mp, canvas = build(rom)
    pt, pm = lz.compress(tiles), lz.compress(mp)
    assert lz.decompress(pt + b"\0" * 8, 0)[0] == tiles and lz.decompress(pm + b"\0" * 8, 0)[0] == mp
    assert DEST + len(pt) + len(pm) <= DEST_END
    (ROOT / "build" / "gfxmgcards.bin").write_bytes(pt + pm)
    lines = ["; generated by tools/mgcards.py: Minigames select cards in English (sys1 #66 tiles, #67 map)", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfxmgcards.bin\""]
    for idx, a in ((TILES, DEST), (MAP, DEST + len(pt))):
        lines.append(f"org ${0xC00000 | TABLE + 6 * idx:06X} : db ${a & 0xFF:02X},${a >> 8 & 0xFF:02X},${a >> 16:02X}")
    (ROOT / "asm" / "gen" / "mgcards.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if "--sheet" in sys.argv:
        from PIL import Image
        im = Image.new("L", (256, 56))
        for (x, y), v in canvas.items():
            im.putpixel((x, y - 144), v * 17)
        im.resize((1024, 224), Image.NEAREST).save(sys.argv[sys.argv.index("--sheet") + 1])
    print(f"mgcards: {len(pt) + len(pm)} bytes at ${DEST:06X}")


if __name__ == "__main__":
    main()
