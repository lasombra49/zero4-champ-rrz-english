"""Mahjong 八連荘 (Minigames mode): the title logo 麻雀伝説 / 八連荘 / パーレンチャン in English.

    python3 -X utf8 tools/mjlogo.py [--sheet OUT.png]   -> build/gfxmjlogo.bin + asm/gen/mjlogo.asm (run by build.py)

The title background is BG1: tiles sys1 #54 (4bpp, VRAM $0000, 594 tiles; VRAM tiles $252-$3FF are free on
that screen) and map sys1 #55 (tile codec, VRAM $5000, 32 x 30). The logo sits in palette-1 cells on plain sky
(colour 15, also colour 15 of the sky's palette 2). Every logo cell (palette 1, plus palette-2 cells that are
pure sky inside the logo box) gets a fresh tile, redrawn: sky, then
  MAHJONG LEGEND   small dark letters (colour 2, soft edge 7) in the dialogue font's English glyphs
  PAARENCHAN       big letters in the logo's style: dithered dark fill (3 / 4, edge 5), rings D, B, 7
                   (tools/luminous.py's 5 x 7 capitals scaled up)
  EIGHT IN A ROW   the reading line's place, as the top line
New blocks go to $F9:0000 (tiles) and $F9:8000 (map); the table entries point there.
"""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx2  # noqa: E402
import lz  # noqa: E402
import luminous  # noqa: E402
from tbl import Table  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
BUILT = ROOT / "build" / "zero4rrz_en.sfc"
TABLE = 0x050000
TILES, MAP = 54, 55
DEST_T, DEST_M, DEST_END = 0xF90000, 0xF98000, 0xFA0000
FREE = 0x252, 0x400
BOX = (8, 7, 24, 17)                  # cols 8-23, rows 7-16
SKY = 15
TOP = ("MAHJONG LEGEND", 59, 120)     # text, glyph cell top y, centre x (screen; the free span differs per row)
BIG = ("PAARENCHAN", 81, 30, 126)     # text, top y, height, centre x
SUB = ("EIGHT IN A ROW", 112, 116)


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


def dialogue_glyphs():
    rom = BUILT.read_bytes()
    en = Table.load(ROOT / "tbl" / "en.tbl")
    t = (ROOT / "build" / "vwf_tables.asm").read_text().split("vwf_adv:")[1]
    adv = [int(x, 16) for x in re.findall(r"\$([0-9A-Fa-f]{2})", t)]
    out = {}
    for ch in set(TOP[0] + SUB[0]):
        c = en.encode(ch)[0]
        o = 0x0FEF10 + 16 * (c - 6)
        out[ch] = (list(rom[o:o + 16]), adv[c])
    return out


def small_text(canvas, text, y0, cx, glyphs):
    w = sum(glyphs[c][1] for c in text) - 1
    x = cx - w // 2
    ink = set()
    for c in text:
        rows, a = glyphs[c]
        for y in range(16):
            for k in range(8):
                if rows[y] >> (7 - k) & 1:
                    ink.add((x + k, y0 + y))
        x += a
    for (x, y) in ink:                                   # soft edge right / below, as the original lettering
        for p in ((x + 1, y), (x, y + 1)):
            if p not in ink and p in canvas and canvas[p] == SKY:
                canvas[p] = 7
    for p in ink:
        if p in canvas:
            canvas[p] = 2


def big_text(canvas, text, y0, h, cx):
    f5 = luminous.F5
    n = len(text)
    pitch = 12
    gw = 8
    x0 = cx - (n * pitch - (pitch - gw)) // 2
    core = set()
    for k, ch in enumerate(text):
        g = f5[ch]
        for r in range(h):
            for c in range(gw):
                if g[r * 7 // h][c * 5 // gw] == "#":
                    core |= {(x0 + k * pitch + c, y0 + r), (x0 + k * pitch + c + 1, y0 + r)}   # bold
    near = lambda pts: {(x + dx, y + dy) for x, y in pts for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    edge = {p for p in core if not near({p}) <= core}
    r1 = near(core) - core
    r2 = near(core | r1) - core - r1
    for pts, v in ((r2, 0xB), (r1, 0xD)):
        for p in pts:
            if p in canvas:
                canvas[p] = v
    for (x, y) in core:
        if (x, y) in canvas:
            canvas[(x, y)] = 5 if (x, y) in edge else (3 if (x + y) % 2 else 4)


def build(rom):
    st, ft, vt = entry(rom, TILES)
    sm, fm, vm = entry(rom, MAP)
    tiles = bytearray(gfx2.sys1_decode(rom, st, ft, vt)[1])
    mp = bytearray(gfx2.sys1_decode(rom, sm, fm, vm)[1])
    assert len(tiles) // 32 == FREE[0]
    words = list(struct.unpack_from(f"<{len(mp) // 2}H", mp))
    c0, r0, c1, r1 = BOX

    def cell_px(e):
        px = tile_px(tiles, e & 0x3FF)
        if e & 0x4000:
            px = [row[::-1] for row in px]
        if e & 0x8000:
            px = px[::-1]
        return px

    cells = []
    for r in range(r0, r1):
        for c in range(c0, c1):
            e = words[r * 32 + c]
            pal = e >> 10 & 7
            if pal == 1 or (pal == 2 and all(v == SKY for row in cell_px(e) for v in row)):
                cells.append((c, r))
    canvas = {(8 * c + x, 8 * r + y): SKY for c, r in cells for y in range(8) for x in range(8)}
    g = dialogue_glyphs()
    small_text(canvas, *TOP, g)
    big_text(canvas, *BIG)
    small_text(canvas, *SUB, g)
    nxt = FREE[0]
    for c, r in cells:
        px = [[canvas[(8 * c + x, 8 * r + y)] for x in range(8)] for y in range(8)]
        tiles += tile_bytes(px)
        words[r * 32 + c] = (words[r * 32 + c] & 0x2000) | 1 << 10 | nxt
        nxt += 1
    assert nxt <= FREE[1]
    return bytes(tiles), struct.pack(f"<{len(words)}H", *words), canvas, cells


def main():
    rom = ROM.read_bytes()
    tiles, mp, canvas, cells = build(rom)
    pt = lz.compress(tiles)
    assert lz.decompress(pt + b"\0" * 8, 0)[0] == tiles
    pm = gfx2.tile_encode(mp, rom[entry(rom, MAP)[0] & 0x3FFFFF])
    assert gfx2.tile_decode(pm, 0)[0] == mp
    assert DEST_T + len(pt) <= DEST_M and DEST_M + len(pm) <= DEST_END
    (ROOT / "build" / "gfxmjlogo_t.bin").write_bytes(pt)
    (ROOT / "build" / "gfxmjlogo_m.bin").write_bytes(pm)
    lines = ["; generated by tools/mjlogo.py: mahjong title logo in English (sys1 #54 tiles, #55 map)", "hirom",
             f"org ${DEST_T:06X} : incbin \"../../build/gfxmjlogo_t.bin\"",
             f"org ${DEST_M:06X} : incbin \"../../build/gfxmjlogo_m.bin\""]
    for idx, a in ((TILES, DEST_T), (MAP, DEST_M)):
        lines.append(f"org ${0xC00000 | TABLE + 6 * idx:06X} : db ${a & 0xFF:02X},${a >> 8 & 0xFF:02X},${a >> 16:02X}")
    (ROOT / "asm" / "gen" / "mjlogo.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if "--sheet" in sys.argv:
        from PIL import Image
        im = Image.new("L", (256, 240))
        for (x, y), v in canvas.items():
            im.putpixel((x, y), v * 17)
        im.crop((48, 48, 208, 144)).resize((640, 384), Image.NEAREST).save(sys.argv[sys.argv.index("--sheet") + 1])
    print(f"mjlogo: {len(cells)} cells redrawn, tiles {len(pt)} bytes at ${DEST_T:06X}, map {len(pm)} at ${DEST_M:06X}")


if __name__ == "__main__":
    main()
