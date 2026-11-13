"""Mahjong final-standing banners in English (the hero posing beside big lettering after a game).

    python3 -X utf8 tools/mjbanner.py   -> build/gfxmjbanner.bin + asm/gen/mjbanner.asm (run by build.py)

After a game in the parlor's mode 3 ($7E:1E20 = 3), $C4:C6D7 ranks the hero's score and loads one banner block
(system-1 LZ, to $7F:2400, shown as 16 x 16 sprites from OAM tables in bank $C4):
  1st  #70  N連勝 (win streak: digits from the same block, table $C4:C890) — 連勝 = cells $40 $42 $44 $46 / +$20
            at x 138 154 168 184
  1st  #71  優勝 (shown instead of the streak in some paths) — 優 cells $00 $02 / $20 $22, 勝 $04 $06 / $24 $26
  2/3  #72  2位 / 3位 — digit 2 cells $00 $02 / $20 $22, digit 3 $04 $06 / $24 $26 (patched in for 3rd), 位
            $08 $0A / $28 $2A
  4th  #73  無念じゃ — 無 $00 $02 / $20 $22, 念 $04 $06 / $24 $26, じゃ $08 $0A $0C / $28 $2A $2C $2E
Lettering: fill F, a ring of B and an outer ring of 9 (#71: 1). English: WIN / STREAK (3 WIN STREAK), YOU WIN,
2ND / 3RD (位 left empty), OH NO! (じゃ left empty). The 4th place backdrop (#69, an alley) has a paper notice
ゴミは... on its wall: its big lettering is redrawn as NO (the fine print below stays illegible). Letters are the 5 x 7 capitals of tools/luminous.py scaled to the box.
New blocks go to $F8:A000 and the table entries point there.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx2  # noqa: E402
import lz  # noqa: E402
import luminous  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
TABLE = 0x050000
DEST, DEST_END = 0xF8A000, 0xF8E000
F5 = dict(luminous.F5)
F5.update({"2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
           "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
           "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"]})


def boxes():
    """block -> list of (cells [(tile, x, y)], lines [(text, glyph w, glyph h)], ring colours)."""
    four = lambda t0, x, y: [(t0, x, y), (t0 + 2, x + 16, y), (t0 + 0x20, x, y + 16), (t0 + 0x22, x + 16, y + 16)]
    return {
        70: [([(0x40, 0, 0), (0x42, 16, 0), (0x44, 30, 0), (0x46, 46, 0),
               (0x60, 0, 16), (0x62, 16, 16), (0x64, 30, 16), (0x66, 46, 16)],
              [("WIN", 9, 11), ("STREAK", 7, 11)], (0xB, 9))],
        71: [(four(0x00, 0, 0), [("YOU", 7, 20)], (0xB, 1)), (four(0x04, 0, 0), [("WIN", 7, 20)], (0xB, 1))],
        72: [(four(0x00, 0, 0), [("2ND", 7, 20)], (0xB, 9)), (four(0x04, 0, 0), [("3RD", 7, 20)], (0xB, 9)),
             (four(0x08, 0, 0), [], (0xB, 9))],                       # 位: left empty
        73: [(four(0x00, 0, 0), [("OH", 10, 20)], (0xB, 9)), (four(0x04, 0, 0), [("NO!", 7, 20)], (0xB, 9)),
             ([(0x08, 0, 0), (0x0A, 16, 0), (0x0C, 32, 0), (0x28, 0, 16), (0x2A, 16, 16), (0x2C, 32, 16),
               (0x2E, 48, 16)], [], (0xB, 9))],                        # じゃ: left empty
    }


def entry(rom, idx):
    o = TABLE + 6 * idx
    return 0xC00000 | (rom[o + 2] & 0x3F) << 16 | rom[o + 1] << 8 | rom[o], rom[o + 5], rom[o + 4]


def put(d, t, x, y, v):
    for p in range(4):
        i = t * 32 + (p // 2) * 16 + 2 * y + (p & 1)
        d[i] = (d[i] & ~(1 << (7 - x)) & 0xFF) | (((v >> p) & 1) << (7 - x))


def scaled(ch, w, h):
    g = F5[ch]
    return [[g[r * 7 // h][c * 5 // w] == "#" for c in range(w)] for r in range(h)]


def canvas(cells, lines, rings):
    w = max(x for _, x, _ in cells) + 16
    h = max(y for _, _, y in cells) + 16
    px = [[0] * w for _ in range(h)]
    core = set()
    total = sum(gh for _, _, gh in lines) + 4 * (len(lines) - 1)
    y = (h - total) // 2
    for text, gw, gh in lines:
        tw = len(text) * gw + (len(text) - 1) * 2
        x = (w - tw) // 2
        for ch in text:
            if ch != " ":
                for r, row in enumerate(scaled(ch, gw, gh)):
                    for c, v in enumerate(row):
                        if v:
                            core.add((x + c, y + r))
            x += gw + 2
        y += gh + 4
    ring1 = {(a + dx, b + dy) for a, b in core for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - core
    ring2 = {(a + dx, b + dy) for a, b in ring1 | core for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - core - ring1
    for pts, v in ((ring2, rings[1]), (ring1, rings[0]), (core, 0xF)):
        for a, b in pts:
            if 0 <= a < w and 0 <= b < h:
                px[b][a] = v
    return px


NOTICE = (69, [[22, 23, 24], [38, 39, 40]])   # the 4th place backdrop's notice ゴミは... (BG2 tiles = block tiles)
C5 = {"N": ["#..#", "##.#", "#.##", "#..#", "#..#"], "O": [".##.", "#..#", "#..#", "#..#", ".##."],
      "D": ["###.", "#..#", "#..#", "#..#", "###."], "U": ["#..#", "#..#", "#..#", "#..#", ".##."],
      "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"], "P": ["###.", "#..#", "###.", "#...", "#..."]}


def notice(rom):
    """#69 with the notice's big lettering (paper rows 0-7 of the tiles below the wall line) redrawn as NO; the
    illegible fine print below it stays."""
    idx, rows = NOTICE
    src, flag, vram = entry(rom, idx)
    d = bytearray(gfx2.sys1_decode(rom, src, flag, vram)[1])
    get = lambda t, x, y: sum(((d[t * 32 + (p // 2) * 16 + 2 * y + (p & 1)] >> (7 - x)) & 1) << p for p in range(4))
    w = 8 * len(rows[0])
    px = [[get(rows[y // 8][x // 8], x % 8, y % 8) for x in range(w)] for y in range(16)]
    paper = {(x, y) for y in range(8) for x in range(15) if px[y][x] in (0xB, 0xE)}
    paper |= {(x, y) for y in range(4, 8) for x in range(15, 19) if px[y][x] in (0xB, 0xE)}
    for (x, y) in paper:
        px[y][x] = 0xE
    x = (15 - 9) // 2
    for c in "NO":
        for r, line in enumerate(C5[c]):
            for k, v in enumerate(line):
                if v == "#":
                    px[1 + r][x + k] = 0xB
        x += len(C5[c][0]) + 1
    for y in range(16):
        for x in range(w):
            put(d, rows[y // 8][x // 8], x % 8, y % 8, px[y][x])
    return d


def build(rom, idx):
    if idx == NOTICE[0]:
        return bytes(notice(rom))
    src, flag, vram = entry(rom, idx)
    d = bytearray(gfx2.sys1_decode(rom, src, flag, vram)[1])
    for cells, lines, rings in boxes()[idx]:
        px = canvas(cells, lines, rings)
        for t0, cx, cy in cells:
            for k, (dx, dy) in enumerate(((0, 0), (8, 0), (0, 8), (8, 8))):
                t = t0 + (k & 1) + (16 if k >= 2 else 0)
                for y in range(8):
                    for x in range(8):
                        put(d, t, x, y, px[cy + dy + y][cx + dx + x])
    return bytes(d)


def main():
    rom = ROM.read_bytes()
    blob, addr = bytearray(), DEST
    lines = ["; generated by tools/mjbanner.py: mahjong standing banners in English (sys1 #70-#73)", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfxmjbanner.bin\""]
    for idx in (69, 70, 71, 72, 73):
        data = build(rom, idx)
        packed = lz.compress(data)
        assert lz.decompress(packed + b"\0" * 8, 0)[0] == data
        lines.append(f"org ${0xC00000 | TABLE + 6 * idx:06X} : db ${addr & 0xFF:02X},${addr >> 8 & 0xFF:02X},"
                     f"${addr >> 16:02X}")
        blob += packed
        addr += len(packed)
    assert addr <= DEST_END
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "gfxmjbanner.bin").write_bytes(blob)
    (ROOT / "asm" / "gen" / "mjbanner.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"mjbanner: {len(blob)} bytes at ${DEST:06X}")


if __name__ == "__main__":
    main()
