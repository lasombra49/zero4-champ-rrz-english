"""VS mode menus in English (mode / players / race / course / points select, "play again?").

    python3 -X utf8 tools/vsmenu.py [--png OUT]   -> build/gfxvsmenu.bin + asm/gen/vsmenu.asm (run by build.py)

The menus are BG3 text (2bpp) from two system-1 LZ blocks (tools/lz.py): #87 $C2:6620 = 190 tiles (VRAM word
$1000; the menu words as 8x16 glyphs, top / bottom tiles, colour 1 with a colour-2 shadow) and #88 $C2:6D60 =
nine 32 x 20 tilemaps of $500 bytes (copied to VRAM $5C80 per screen by $84:EF7D), entries palette << 10 | tile;
each menu item has its own palette (the cursor highlight swaps palettes). Screen order in the block: mode select,
players (1-4), race select, course select (with the 400 m / 1000 m column), points (1/3/5), players (1P vs COM / 2P),
card-mode course select, points (3/4/5), play again (yes / no). The header sits in a box of frame tiles $B6-$BD.
English: header and item rows are rewritten in the dialogue font's capitals (the same typeface as the Latin the
menus already had) drawn into the tile slots only the Japanese used; the cells that were already English
(player counts, distances) keep their tiles. The new blocks go to $FC:8000 and table entries 87 / 88 point there.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402
import mkfont  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
TABLE = 0x050000
FONT_IDX, MAP_IDX = 87, 88
DEST, DEST_END = 0xFC8000, 0xFCC000
NTILES = 190
SCR = 0x500
FRAME = {"tl": 0xB6, "t": 0xB7, "tr": 0xB8, "l": 0xB9, "r": 0xBA, "bl": 0xBB, "b": 0xBC, "br": 0xBD}
# screen -> (header text, header top row, [(row, col, text, keep_cols_from)])  keep_cols_from: cells at or right of
# this column stay as they are (None = the whole row is rewritten)
# Columns may be halves: text is drawn into its own tiles at any pixel position (2026-12-18, user: "center these
# better"). Item columns are left-aligned blocks whose longest line is centred on x = 128; headers are centred
# on 128 too, odd-length ones half a cell off the grid (their boxes are then an even number of cells wide).
SCREENS = {
    0: ("MODE SELECT", 0, [(6, 10.5, "NORMAL MODE"), (9, 10.5, "CARD MODE"), (12, 10.5, "RANKING")]),
    1: ("PLAYERS", 0, []),
    2: ("RACE SELECT", 0, [(6, 9, "0-400M/0-1000M"), (9, 9, "TOP SPEED")]),
    3: ("COURSE SELECT", 0, [(6, 8, "DRY COURSE", 19), (11, 8, "WET COURSE", 19), (16, 8, "ICE COURSE", 19)]),
    4: ("POINTS", 0, [(6, 11, "FIRST TO 1"), (9, 11, "FIRST TO 3"), (12, 11, "FIRST TO 5")]),
    5: ("PLAYERS", 0, []),
    6: ("COURSE SELECT", 0, [(6, 10, "DRY COURSE"), (9, 10, "WET COURSE"), (12, 10, "ICE COURSE"),
                             (15, 10, "MIXED COURSE")]),
    7: ("POINTS", 0, [(6, 11, "FIRST TO 3"), (9, 11, "FIRST TO 4"), (12, 11, "FIRST TO 5")]),
    8: ("PLAY AGAIN?", 3, [(11, 10.5, "YES"), (11, 19, "NO")]),   # pair centred on 128
}


def block(d, idx):
    o = TABLE + 6 * idx
    src = (d[o + 2] & 0x3F) << 16 | d[o + 1] << 8 | d[o]
    return bytearray(lz.decompress(d, src)[0])


def strip(rom, text, x0):
    """Text at pixel x0 -> {(cell, half): 2bpp tile} for the cells it touches: colour 1 ink, colour 2 shadow
    right and below (the menus' own style)."""
    ink = set()
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        g = [0] * 7 + [0x7C] + [0] * 8 if ch == "-" else mkfont.cell_glyph(rom, ch)   # dash at mid-capital
        ink |= {(x0 + 8 * i + x, y) for y in range(16) for x in range(8) if g[y] & (0x80 >> x)}
    px = {}
    for x, y in ink:
        for dx, dy in ((1, 0), (0, 1), (1, 1)):
            if (x + dx, y + dy) not in ink and y + dy < 16:
                px[(x + dx, y + dy)] = 2
    for p in ink:
        px[p] = 1
    out = {}
    for (x, y), v in px.items():
        t = out.setdefault((x // 8, y // 8), bytearray(16))
        t[2 * (y % 8)] |= (v & 1) << (7 - x % 8)
        t[2 * (y % 8) + 1] |= (v >> 1) << (7 - x % 8)
    return out


# Course select (screen 3) recolours each course row from column 10 for 8 cells ($84:EEE1: LDY #8; the dim
# calls and the cursor table pass the row offsets): the Japanese names started there, "DRY COURSE" starts at
# column 8, so "WE" / "IC" stayed white. The name offsets move 2 cells left and the count becomes 10 (the
# distance column then also covers 2 blank cells on its right).
HILITE = {0x84EE99: 0x0194, 0x84EE9F: 0x02D4, 0x84EEA5: 0x0414,
          0x84EEFE: 0x0194, 0x84EF02: 0x0194, 0x84EF06: 0x02D4, 0x84EF0A: 0x02D4, 0x84EF0E: 0x0414,
          0x84EF12: 0x0414}
HILITE_COUNT = 0x84EEEC


def build(rom):
    tiles = block(rom, FONT_IDX)
    maps = block(rom, MAP_IDX)
    orig = bytes(maps)
    ent = lambda s, r, c: struct.unpack_from("<H", maps, s * SCR + (r * 32 + c) * 2)[0]
    put = lambda s, r, c, v: struct.pack_into("<H", maps, s * SCR + (r * 32 + c) * 2, v)
    # cells written below are cleared first; the tiles still referenced afterwards are kept
    edits = []
    for s, (head, hrow, items) in SCREENS.items():
        for r in range(hrow, hrow + 4):
            edits.append((s, r, 0, 32))
        for it in items:
            row, col, text = it[:3]
            keep = it[3] if len(it) > 3 else 32
            if s == 8:                         # YES / NO share a row: clear the span of both
                edits.append((s, row, 8, 24))
                edits.append((s, row + 1, 8, 24))
            else:
                edits.append((s, row, 0, keep))
                edits.append((s, row + 1, 0, keep))
    attrs = {}
    for s, r, c0, c1 in edits:
        for c in range(c0, c1):
            e = ent(s, r, c)
            if e & 0x3FF and (e & 0x3FF) not in FRAME.values():
                attrs.setdefault((s, r), e & 0xFC00)
            elif e & 0x3FF:
                attrs.setdefault((s, r, "frame"), e & 0xFC00)
            put(s, r, c, 0)
    used = {ent(s, r, c) & 0x3FF for s in range(len(maps) // SCR) for r in range(20) for c in range(32)}
    used |= set(FRAME.values()) | {0}
    free = [t for t in range(1, NTILES) if t not in used]
    cache = {}

    def tile(data):
        data = bytes(data)
        if data not in cache:
            assert free, "vsmenu: out of BG3 tiles"
            n = free.pop(0)
            tiles[n * 16:n * 16 + 16] = data
            cache[data] = n
        return cache[data]

    def text(s, r, x0, t, attr):
        """t with its left edge at pixel x0 (any x: the tiles are drawn for that position)."""
        for (c, half), data in strip(rom, t, x0).items():
            assert c <= 31, t
            put(s, r + half, c, attr | tile(data))

    for s, (head, hrow, items) in SCREENS.items():
        x0 = 128 - 4 * len(head)
        c0 = x0 // 8 - 1
        w = (x0 + 8 * len(head) - 1) // 8 + 2 - c0
        hattr = attrs.get((s, hrow + 1), 0x1C00)
        fattr = attrs.get((s, hrow, "frame"), 0)
        put(s, hrow, c0, fattr | FRAME["tl"]); put(s, hrow, c0 + w - 1, fattr | FRAME["tr"])
        put(s, hrow + 3, c0, fattr | FRAME["bl"]); put(s, hrow + 3, c0 + w - 1, fattr | FRAME["br"])
        for c in range(c0 + 1, c0 + w - 1):
            put(s, hrow, c, fattr | FRAME["t"]); put(s, hrow + 3, c, fattr | FRAME["b"])
        for r in (hrow + 1, hrow + 2):
            put(s, r, c0, fattr | FRAME["l"]); put(s, r, c0 + w - 1, fattr | FRAME["r"])
        text(s, hrow + 1, x0, head, hattr)
        for it in items:
            row, col, t = it[:3]
            attr = attrs.get((s, row), 0x0400)
            if s == 8:     # YES and NO have their own palettes (the cursor swaps them): take each from its cells
                attr = struct.unpack_from("<H", orig, s * SCR + (row * 32 + (9 if t == "YES" else 19)) * 2)[0] & 0xFC00
            text(s, row, int(col * 8), t, attr)
    return bytes(tiles), bytes(maps), len(cache)


def main():
    rom = ROM.read_bytes()
    t, m, n = build(rom)
    blob, addr = bytearray(), DEST
    lines = ["; generated by tools/vsmenu.py: VS mode menus in English (sys1 #87 / #88)", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfxvsmenu.bin\""]
    for idx, data in ((FONT_IDX, t), (MAP_IDX, m)):
        packed = lz.compress(data)
        assert lz.decompress(packed + b"\0" * 8, 0)[0] == data
        lines.append(f"org ${0xC00000 | TABLE + 6 * idx:06X} : db ${addr & 0xFF:02X},${addr >> 8 & 0xFF:02X},"
                     f"${addr >> 16:02X}")
        blob += packed
        addr += len(packed)
    assert addr <= DEST_END
    for a, v in HILITE.items():
        assert rom[a & 0x3FFFFF:(a & 0x3FFFFF) + 2] == struct.pack("<H", v), hex(a)
        lines.append(f"org ${a:06X} : dw ${v - 4:04X}")
    assert rom[HILITE_COUNT & 0x3FFFFF] == 8
    lines.append(f"org ${HILITE_COUNT:06X} : db 10")
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "gfxvsmenu.bin").write_bytes(blob)
    (ROOT / "asm" / "gen" / "vsmenu.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"vsmenu: {n} glyphs, {len(blob)} bytes at ${DEST:06X}")
    if "--png" in sys.argv:
        from PIL import Image
        pal = [(0, 0, 40), (255, 255, 255), (90, 90, 160), (0, 255, 255)]
        im = Image.new("RGB", (256, 9 * 160))
        for s in range(9):
            for r in range(20):
                for c in range(32):
                    tt = struct.unpack_from("<H", m, s * SCR + (r * 32 + c) * 2)[0] & 0x3FF
                    for y in range(8):
                        for x in range(8):
                            v = ((t[tt * 16 + 2 * y] >> (7 - x)) & 1) | (((t[tt * 16 + 2 * y + 1] >> (7 - x)) & 1) << 1)
                            if v:
                                im.putpixel((c * 8 + x, s * 160 + r * 8 + y), pal[v])
        im.save(sys.argv[sys.argv.index("--png") + 1])


if __name__ == "__main__":
    main()
