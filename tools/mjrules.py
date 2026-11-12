"""Mahjong rule screen (ルール設定) in English.

    python3 -X utf8 tools/mjrules.py [--png OUT]   -> build/gfxmjrules.bin + asm/gen/mjrules.asm (run by build.py)

The screen (mahjong parlor, after the lineup) is BG3 text, 2bpp, palette 0 (colour 3 white; the header box filled
with colour 1): tiles = system-1 LZ block #40 ($C3:3B44, 198 tiles, VRAM word $1000), map = #41 ($C3:4204,
32 x 30 entries, to $7F:E000 then VRAM $5C00). Every word is a run of 8 x 16 glyph pieces (top / bottom tile).
The option values the cursor toggles come from a table at $C3:0EE0: 8 options x 2 values x (4 top + 4 bottom
map words), options in screen order (left column then right, row by row): ハコシタ 継続 / 終了, くいなおし
許可 / 禁止, 割れ目 無し / 有り, 赤ドラ 無し / 有り, ヤキトリ 有り / 無し, ダブロン 有り / 頭ハネ, ウマ 有り / 無し,
トリプル 流局 / 有り. English: the dialogue font's capitals (8 x 16 cells, as tools/vsmenu.py) drawn into the
tile slots the Japanese words used; values get 4 cells (left aligned, as the original). Mahjong terms stay in their
usual romanized English (UMA, YAKITORI, WAREME, RED DORA).
New blocks go to $FD:8000 and table entries 40 / 41 point there.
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
TILES_IDX, MAP_IDX = 40, 41
DEST, DEST_END = 0xFD8000, 0xFDA000
VALUES = 0x030EE0
ATTR = 0x2000
FRAME = {0xAF, 0xB0, 0xB1}
HEADER = (2, 11, 10, "RULES")                    # row, first column, cells, text (box fill colour 1)
START = (24, 9, 14, "GAME START")
# (row, label column, label, value column)
ROWS = [(6, 1, "BUST", 10), (6, 16, "SWAP CALLS", 27), (10, 1, "WAREME", 10), (10, 16, "RED DORA", 27),
        (14, 1, "YAKITORI", 10), (14, 16, "DOUBLE RON", 27), (18, 1, "UMA", 10), (18, 16, "TRIPLE RON", 27)]
OPTIONS = [("PLAY", "END"), ("YES", "NO"), ("NO", "YES"), ("NO", "YES"), ("YES", "NO"), ("YES", "NO"),
           ("YES", "NO"), ("DRAW", "YES")]   # 継続/終了 許可/禁止 ... ダブロン 頭ハネ = only one winner: NO


def block(d, idx):
    o = TABLE + 6 * idx
    return bytearray(lz.decompress(d, (d[o + 2] & 0x3F) << 16 | d[o + 1] << 8 | d[o])[0])


def glyph_tiles(rom, ch, bg):
    """8 x 16 capital -> (top, bottom) 2bpp tiles: colour 3 on colour bg."""
    g = mkfont.glyph(rom, mkfont.REUSE[ch])
    out = []
    for half in (0, 8):
        t = bytearray(16)
        for y in range(8):
            for x in range(8):
                v = 3 if g[half + y] & (0x80 >> x) else bg
                t[2 * y] |= (v & 1) << (7 - x)
                t[2 * y + 1] |= (v >> 1) << (7 - x)
        out.append(bytes(t))
    return out


def build(rom):
    tiles = block(rom, TILES_IDX)
    m = block(rom, MAP_IDX)
    ent = lambda r, c: struct.unpack_from("<H", m, (r * 32 + c) * 2)[0]
    put = lambda r, c, v: struct.pack_into("<H", m, (r * 32 + c) * 2, v)
    vals = bytearray(rom[VALUES:VALUES + 16 * 16])
    freed = set()
    for k in range(16 * 8):
        freed.add(struct.unpack_from("<H", vals, 2 * k)[0] & 0x3FF)
    cells = [(r, c) for r in (HEADER[0], HEADER[0] + 1) for c in range(HEADER[1], HEADER[1] + HEADER[2])]
    cells += [(r, c) for r in (START[0], START[0] + 1) for c in range(START[1], START[1] + START[2])]
    cells += [(r + h, c) for r, *_ in ROWS[::2] for h in (0, 1) for c in range(1, 31)]
    for r, c in cells:
        freed.add(ent(r, c) & 0x3FF)
        put(r, c, ATTR)
    used = {ent(r, c) & 0x3FF for r in range(30) for c in range(32)}
    free = sorted(t for t in freed - used - FRAME if t)
    cache = {}

    def tile_for(ch, bg=0):
        if (ch, bg) not in cache:
            a, b = free.pop(0), free.pop(0)
            top, bot = glyph_tiles(rom, ch, bg)
            tiles[a * 16:a * 16 + 16], tiles[b * 16:b * 16 + 16] = top, bot
            cache[(ch, bg)] = (a, b)
        return cache[(ch, bg)]

    def text(r, c, s, bg=0, width=None):
        for i, ch in enumerate(s.ljust(width or len(s))):
            if ch == " ":
                if bg:
                    a, b = tile_for(" ", bg) if (" ", bg) in cache else tile_blank(bg)
                    put(r, c + i, ATTR | a); put(r + 1, c + i, ATTR | b)
                continue
            a, b = tile_for(ch, bg)
            put(r, c + i, ATTR | a)
            put(r + 1, c + i, ATTR | b)

    def tile_blank(bg):
        a = free.pop(0)
        tiles[a * 16:a * 16 + 16] = bytes([0xFF if bg & 1 else 0, 0xFF if bg & 2 else 0] * 8)
        cache[(" ", bg)] = (a, a)
        return a, a

    row, c0, n, s = HEADER
    text(row, c0, s.center(n), bg=1)
    row, c0, n, s = START
    text(row, c0, s.center(n))
    for k, (r, lc, label, vc) in enumerate(ROWS):
        text(r, lc, label)
        text(r, vc, OPTIONS[k][0])
        for v, word in enumerate(OPTIONS[k]):
            ws = []
            for half in (0, 1):
                for i, ch in enumerate(word.ljust(4)):
                    ws.append(ATTR | (tile_for(ch)[half] if ch != " " else 0))
            struct.pack_into("<8H", vals, 32 * k + 16 * v, *ws)
    return bytes(tiles), bytes(m), bytes(vals), len(free)


def main():
    rom = ROM.read_bytes()
    t, m, vals, left = build(rom)
    blob, addr = bytearray(), DEST
    lines = ["; generated by tools/mjrules.py: mahjong rule screen in English (sys1 #40 / #41, values $C3:0EE0)",
             "hirom", f"org ${DEST:06X} : incbin \"../../build/gfxmjrules.bin\""]
    for idx, data in ((TILES_IDX, t), (MAP_IDX, m)):
        packed = lz.compress(data)
        assert lz.decompress(packed + b"\0" * 8, 0)[0] == data
        lines.append(f"org ${0xC00000 | TABLE + 6 * idx:06X} : db ${addr & 0xFF:02X},${addr >> 8 & 0xFF:02X},"
                     f"${addr >> 16:02X}")
        blob += packed
        addr += len(packed)
    assert addr <= DEST_END
    lines.append(f"org ${0xC00000 | VALUES:06X}")
    for k in range(0, len(vals), 16):
        lines.append("dw " + ",".join(f"${x:04X}" for x in struct.unpack_from("<8H", vals, k)))
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "gfxmjrules.bin").write_bytes(blob)
    (ROOT / "asm" / "gen" / "mjrules.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"mjrules: {len(blob)} bytes at ${DEST:06X}, {left} tiles left")


if __name__ == "__main__":
    main()
