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
SCREENS = {
    0: ("MODE SELECT", 0, [(6, 12, "NORMAL MODE"), (9, 12, "CARD MODE"), (12, 12, "RANKING")]),
    1: ("PLAYERS", 0, []),
    2: ("RACE SELECT", 0, [(6, 11, "0-400M/0-1000M"), (9, 11, "TOP SPEED")]),
    3: ("COURSE SELECT", 0, [(6, 8, "DRY COURSE", 19), (11, 8, "WET COURSE", 19), (16, 8, "ICE COURSE", 19)]),
    4: ("POINTS", 0, [(6, 11, "FIRST TO 1"), (9, 11, "FIRST TO 3"), (12, 11, "FIRST TO 5")]),
    5: ("PLAYERS", 0, []),
    6: ("COURSE SELECT", 0, [(6, 11, "DRY COURSE"), (9, 11, "WET COURSE"), (12, 11, "ICE COURSE"),
                             (15, 11, "MIXED COURSE")]),
    7: ("POINTS", 0, [(6, 11, "FIRST TO 3"), (9, 11, "FIRST TO 4"), (12, 11, "FIRST TO 5")]),
    8: ("PLAY AGAIN?", 3, [(11, 9, "YES"), (11, 19, "NO")]),
}


def block(d, idx):
    o = TABLE + 6 * idx
    src = (d[o + 2] & 0x3F) << 16 | d[o + 1] << 8 | d[o]
    return bytearray(lz.decompress(d, src)[0])


def glyph_tiles(rom, ch):
    """8x16 glyph -> (top, bottom) 2bpp tiles: colour 1 ink, colour 2 shadow right and below."""
    if ch == "-":
        g = [0] * 7 + [0x7C] + [0] * 8       # a dash at the capitals' middle
    else:
        g = mkfont.glyph(rom, mkfont.REUSE[ch])
    ink = {(x, y) for y in range(16) for x in range(8) if g[y] & (0x80 >> x)}
    px = {}
    for x, y in ink:
        for dx, dy in ((1, 0), (0, 1), (1, 1)):
            if (x + dx, y + dy) not in ink and x + dx < 8 and y + dy < 16:
                px[(x + dx, y + dy)] = 2
    for p in ink:
        px[p] = 1
    out = []
    for half in (0, 8):
        t = bytearray(16)
        for (x, y), v in px.items():
            if half <= y < half + 8:
                t[2 * (y - half)] |= (v & 1) << (7 - x)
                t[2 * (y - half) + 1] |= (v >> 1) << (7 - x)
        out.append(bytes(t))
    return out


def build(rom):
    tiles = block(rom, FONT_IDX)
    maps = block(rom, MAP_IDX)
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
            if s == 8:
                edits.append((s, row, col, col + 4))
                edits.append((s, row + 1, col, col + 4))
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

    def tile_for(ch):
        if ch not in cache:
            top, bot = glyph_tiles(rom, ch)
            a, b = free.pop(0), free.pop(0)
            tiles[a * 16:a * 16 + 16], tiles[b * 16:b * 16 + 16] = top, bot
            cache[ch] = (a, b)
        return cache[ch]

    def text(s, r, c, t, attr):
        assert c + len(t) <= 31, t
        for i, ch in enumerate(t):
            if ch == " ":
                continue
            a, b = tile_for(ch)
            put(s, r, c + i, attr | a)
            put(s, r + 1, c + i, attr | b)

    for s, (head, hrow, items) in SCREENS.items():
        w = len(head) + 2
        c0 = 16 - (w + 1) // 2
        hattr = attrs.get((s, hrow + 1), 0x1C00)
        fattr = attrs.get((s, hrow, "frame"), 0)
        put(s, hrow, c0, fattr | FRAME["tl"]); put(s, hrow, c0 + w - 1, fattr | FRAME["tr"])
        put(s, hrow + 3, c0, fattr | FRAME["bl"]); put(s, hrow + 3, c0 + w - 1, fattr | FRAME["br"])
        for c in range(c0 + 1, c0 + w - 1):
            put(s, hrow, c, fattr | FRAME["t"]); put(s, hrow + 3, c, fattr | FRAME["b"])
        for r in (hrow + 1, hrow + 2):
            put(s, r, c0, fattr | FRAME["l"]); put(s, r, c0 + w - 1, fattr | FRAME["r"])
        text(s, hrow + 1, c0 + 1, head, hattr)
        for it in items:
            row, col, t = it[:3]
            text(s, row, col, t, attrs.get((s, row), 0x0400))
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
