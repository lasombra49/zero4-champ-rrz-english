"""ギャンブルの鬼 (Minigames mode): graphics in English.

    python3 -X utf8 tools/gamblegfx.py   -> build/gfxgamble.bin + asm/gen/gamblegfx.asm (run by build.py)

The minigame loads its graphics from the third graphics table at $C9:0000 (6-byte entries: 24-bit source, 24-bit
destination; loader $81:892C, codecs as tools/gfx2.py):
  #$25  HUD font, 2bpp to VRAM $4000 (BG3): 8x16 cells, top tile n, bottom n+16. 所持金 = tiles 2-7, 目標 =
        tiles 8-11; ink 3 on 0. English: CASH / GOAL in the dialogue font's English glyphs (tools/mkfont.py,
        read from the built ROM's $CF:EF10) with their VWF advances.
  #$21 / #$22  title screen BG2: tiles (lz, VRAM $1000, 1024 tiles) and map (tile codec, VRAM $5000, 32 x 32),
        greys 8 (ink) to F (paper) of palette 1. The logo ギャンブルの / 鬼 (map rows 3-23) is redrawn as
        GAMBLING / DEMON, set in TeX Gyre Bonum Bold (GUST e-foundry, GFL licence; installed in the work
        container) antialiased onto those greys. Map cells outside the logo keep their tiles; the logo's cells
        get deduplicated new tiles in the slots nothing else uses.
  #$2A  sprites (tile codec, VRAM $0000): the closing おしまい -> THE END (see ending()).
New blocks go to $F8:E000 (HUD), $FA:0000 (title) and $F9:C000 (sprites); the table entries point there.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx2  # noqa: E402
import lz  # noqa: E402
from tbl import Table  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
BUILT = ROOT / "build" / "zero4rrz_en.sfc"
TABLE = 0x090000
DEST, DEST_END = 0xF8E000, 0xF8E800          # $F8:E800 mgmenus, $F8:F000 mjtitle
ENDING_DEST = 0xF9C000
LABELS = {0x25: [(range(2, 8), "CASH"), (range(8, 12), "GOAL")]}


def entry(rom, idx):
    e = rom[TABLE + 6 * idx:TABLE + 6 * idx + 6]
    return int.from_bytes(e[:3], "little"), int.from_bytes(e[3:], "little")


def put2(d, t, x, y, v):
    for p in range(2):
        i = t * 16 + 2 * y + p
        d[i] = (d[i] & ~(1 << (7 - x)) & 0xFF) | (((v >> p) & 1) << (7 - x))


def glyphs():
    """English dialogue glyphs from the built ROM: char -> (16 rows of 8-bit masks, advance)."""
    rom = BUILT.read_bytes()
    en = Table.load(ROOT / "tbl" / "en.tbl")
    t = (ROOT / "build" / "vwf_tables.asm").read_text().split("vwf_adv:")[1]
    adv = [int(x, 16) for x in re.findall(r"\$([0-9A-Fa-f]{2})", t)]
    out = {}
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?.-' ":
        c = en.encode(ch)[0]
        o = 0x0FEF10 + 16 * (c - 6)
        out[ch] = (list(rom[o:o + 16]), adv[c])
    return out


def hud(rom):
    src, dst = entry(rom, 0x25)
    d = bytearray(gfx2.decode(rom, src, dst)[1])
    g = glyphs()
    for tiles, text in LABELS[0x25]:
        tiles = list(tiles)
        w = 8 * len(tiles)
        canvas = [[0] * w for _ in range(16)]
        tw = sum(g[c][1] for c in text) - 1
        x = (w - tw) // 2
        for c in text:
            rows, a = g[c]
            for y in range(16):
                for k in range(8):
                    if rows[y] >> (7 - k) & 1 and 0 <= x + k < w:
                        canvas[y][x + k] = 3
            x += a
        for n, t in enumerate(tiles):
            for y in range(16):
                for k in range(8):
                    put2(d, t + (16 if y >= 8 else 0), k, y % 8, canvas[y][8 * n + k])
    return bytes(d)


FONT = Path("/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyrebonum-bold.otf")
TITLE_ROWS = (3, 24)
TITLE_TEXT = [("GAMBLING", 36, 56), ("DEMON", 54, 132)]     # text, font size, centre y
TITLE_DEST = 0xFA0000
ART = ROOT / "tools" / "art" / "gamble_title.png"   # made by --render from FONT


def title(rom):
    """(tiles, map) of the title screen with the English logo."""
    import struct
    from PIL import Image, ImageDraw, ImageFont
    (st, dt), (sm, dm) = entry(rom, 0x21), entry(rom, 0x22)
    tiles = bytearray(gfx2.decode(rom, st, dt)[1])
    mp = list(struct.unpack("<1024H", gfx2.decode(rom, sm, dm)[1]))
    r0, r1 = TITLE_ROWS
    if "--render" in sys.argv or not ART.exists():           # the lettering, kept in git as ART
        im = Image.new("L", (256, 8 * r1), 255)
        dr = ImageDraw.Draw(im)
        for text, size, cy in TITLE_TEXT:
            f = ImageFont.truetype(str(FONT), size)
            bb = dr.textbbox((0, 0), text, font=f)
            dr.text((128 - (bb[2] - bb[0]) // 2 - bb[0], cy - (bb[3] - bb[1]) // 2 - bb[1]), text, font=f, fill=0)
        ART.parent.mkdir(exist_ok=True)
        im.save(ART)
    im = Image.open(ART).convert("L")
    px = lambda x, y: 0xF - round((255 - im.getpixel((x, y))) * 7 / 255)
    keep = {e & 0x3FF for k, e in enumerate(mp) if not r0 <= k // 32 < r1}
    free = (t for t in range(1024) if t not in keep)
    made = {}
    for r in range(r0, r1):
        for c in range(32):
            cell = tile_bytes4([[px(8 * c + x, 8 * r + y) for x in range(8)] for y in range(8)])
            if cell not in made:
                t = next(free)
                tiles[32 * t:32 * t + 32] = cell
                made[cell] = t
            mp[r * 32 + c] = 1 << 10 | made[cell]
    return bytes(tiles), struct.pack("<1024H", *mp)


def tile_bytes4(px):
    b = bytearray(32)
    for y in range(8):
        for x in range(8):
            for p in range(4):
                if px[y][x] >> p & 1:
                    b[(p // 2) * 16 + 2 * y + (p & 1)] |= 1 << (7 - x)
    return bytes(b)


def ending(rom):
    """#$2A (sprites, tile codec, VRAM $0000; 16 tiles a row): the closing おしまい (fill 5, outline 1; tile
    rows 12-15, cols 6-15) -> THE END."""
    import luminous
    src, dst = entry(rom, 0x2A)
    d = bytearray(gfx2.decode(rom, src, dst)[1])
    x0, y0, x1, y1 = 48, 96, 128, 128
    core = set()
    gw, gh, pitch = 7, 14, 11
    x = x0 + (x1 - x0 - (7 * pitch - (pitch - gw))) // 2
    for ch in "THE END":
        if ch != " ":
            g = luminous.F5[ch]
            for r in range(gh):
                for c in range(gw):
                    if g[r * 7 // gh][c * 5 // gw] == "#":
                        core |= {(x + c, 103 + r), (x + c + 1, 103 + r)}
        x += pitch
    ring = {(a + dx, b + dy) for a, b in core for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - core
    for y in range(y0, y1):
        for xx in range(x0, x1):
            v = 5 if (xx, y) in core else 1 if (xx, y) in ring else 0
            t = (y // 8) * 16 + xx // 8
            for p in range(4):
                i = t * 32 + (p // 2) * 16 + 2 * (y % 8) + (p & 1)
                d[i] = (d[i] & ~(1 << (7 - xx % 8)) & 0xFF) | (((v >> p) & 1) << (7 - xx % 8))
    return bytes(d)


def main():
    rom = ROM.read_bytes()
    blob, addr = bytearray(), DEST
    lines = ["; generated by tools/gamblegfx.py: ギャンブルの鬼 graphics in English ($C9 table)", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfxgamble.bin\""]
    tt, tm = title(rom)
    pt = lz.compress(tt)
    assert lz.decompress(pt + b"\0" * 8, 0)[0] == tt
    pm = gfx2.tile_encode(tm, rom[entry(rom, 0x22)[0] & 0x3FFFFF])
    assert gfx2.tile_decode(pm, 0)[0] == tm
    (ROOT / "build" / "gfxgambletitle.bin").write_bytes(pt + pm)
    lines += [f"org ${TITLE_DEST:06X} : incbin \"../../build/gfxgambletitle.bin\"",
              f"org ${0xC00000 | TABLE + 6 * 0x21:06X} : dl ${TITLE_DEST:06X}",
              f"org ${0xC00000 | TABLE + 6 * 0x22:06X} : dl ${TITLE_DEST + len(pt):06X}"]
    assert len(pt) + len(pm) <= 0x10000
    for idx, fn in ((0x25, hud),):
        data = fn(rom)
        packed = gfx2.tile_encode(data, rom[entry(rom, idx)[0] & 0x3FFFFF])   # same codec as the original
        assert gfx2.tile_decode(packed, 0)[0] == data
        lines.append(f"org ${0xC00000 | TABLE + 6 * idx:06X} : dl ${addr:06X}")
        blob += packed
        addr += len(packed)
    assert addr <= DEST_END
    data = ending(rom)
    packed = gfx2.tile_encode(data, rom[entry(rom, 0x2A)[0] & 0x3FFFFF])
    assert gfx2.tile_decode(packed, 0)[0] == data and ENDING_DEST + len(packed) <= 0xFA0000
    (ROOT / "build" / "gfxgambleend.bin").write_bytes(packed)
    lines += [f"org ${ENDING_DEST:06X} : incbin \"../../build/gfxgambleend.bin\"",
              f"org ${0xC00000 | TABLE + 6 * 0x2A:06X} : dl ${ENDING_DEST:06X}"]
    (ROOT / "build" / "gfxgamble.bin").write_bytes(blob)
    (ROOT / "asm" / "gen" / "gamblegfx.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"gamblegfx: {len(blob)} bytes at ${DEST:06X}")


if __name__ == "__main__":
    main()
