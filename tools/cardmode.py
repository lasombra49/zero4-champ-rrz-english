"""VS Card Mode screen in English: tune strips, course tags, win / loss and race-number boxes, part icon labels.

    python3 -X utf8 tools/cardmode.py [--png OUT]   -> build/gfxcardmode.bin + asm/gen/cardmode.asm (run by build.py)

The screen's BG1 tiles are system-2 block #77 ($EA:B6FF, LZSS, 580 4bpp tiles to VRAM 0; decoded into $7F:0000 and
sent by DMA, so the block may grow: VRAM is free up to word $3000, BG3's tiles). The code builds the screen from
tables in bank $E1 (16-bit map entries):
  $E1:88C7  tune strips, 6 + 2 words per row, top / bottom row each: ECU / ports / bore / weight / aero
            (orange, palette 7, lettering colour 9; strip 5 borrowed strip 1's end tiles: it gets its own)
  $E1:89A7  course tags ドライ / ウェット / アイス, 3 x 2 tiles, palettes 3 and 2 (purple, letters 1 with an A edge)
  $E1:8A9B  part icons, 3 x 3 tiles each: intercooler, S / M / B turbo, super / hyper charger, 4 / 5 / 6MT,
            slick / rain / studless tyres; the label is the top row (colour 5 on the icon's frame, rows 3-7);
            the normal-tyre icon ($A0-$A2) is placed by code. Labels share tiles (ス of スーパー starts スリック and
            スタッドレス), so each translated label gets three new tiles and its icon's table row points there.
Header boxes (palette 7, letters F with a 9 shadow on a 4 x 4 pattern): 勝 / 敗 beside the win / loss digits
become W / L, 第 N 戦 becomes RACE N. Names follow the tune screen (tools/tunescreen.py).
The new block goes to $FD:4000 and table entry 77 points there.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx2  # noqa: E402
import vsplates  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
GTABLE = 0x140000
IDX = 77
SRC = 0x2AB6FF
DEST, DEST_END = 0xFD4000, 0xFD8000
MAX_TILES = 0x300
C9, C5 = vsplates.C9, dict(vsplates.C5)
C5.update({"/": ["..#", "..#", ".#.", "#..", "#.."], "F": ["###", "#..", "##.", "#..", "#.."]})
STRIPS = [("ECU TUNE", 0x2188C7), ("PORT POLISH", 0x2188E7), ("BORE-UP", 0x218907), ("WEIGHT CUT", 0x218927),
          ("AERO TUNE", 0x218947)]
EMPTY = ((0xF1, 0xF2, 0xF3), (0xFA, 0xFB, 0xFC))
TAGS = [("DRY", (0x7B, 0x7C, 0x7D), (0x8A, 0x8B, 0x8C)), ("WET", (0x99, 0x9A, 0x9B), (0xA6, 0xA7, 0xA8)),
        ("ICE", (0xB1, 0xB2, 0xB3), (0xBD, 0xBE, 0xBF))]
ICONS = 0x218A9B                       # 9 words per icon
LABELS = {0: "INTER", 4: "SUPER", 5: "HYPER", 9: "SLICK", 10: "RAIN", 11: "STUD"}
NORMAL_TYRE = (0xA0, 0xA1, 0xA2)
ICON_BG = (0xA3, 0xA4, 0xA5)           # an empty icon's top row
HEADER = [("W", (0x1DD, 0x1DE), (0x1E9, 0x1EA)), ("L", (0x1DF, 0x1E0), (0x1EB, 0x1EC)),
          ("RACE", (0x1FA, 0x1FB), (0x209, 0x20A)), ("", (0x1FC, 0x1FD), (0x20B, 0x20C))]
PATTERN = ["caab", "adba", "abca", "baab"]   # header box fill, from row 2 down


class Tiles:
    def __init__(self, data):
        self.t = bytearray(data)

    def get(self, ti, x, y):
        o = ti * 32
        return sum(((self.t[o + (p // 2) * 16 + 2 * y + (p & 1)] >> (7 - x)) & 1) << p for p in range(4))

    def put(self, ti, x, y, v):
        o = ti * 32
        for p in range(4):
            i = o + (p // 2) * 16 + 2 * y + (p & 1)
            self.t[i] = (self.t[i] & ~(1 << (7 - x)) & 0xFF) | (((v >> p) & 1) << (7 - x))

    def new(self):
        n = len(self.t) // 32
        self.t += bytes(32)
        return n

    def grid(self, rows):
        """rows of tile numbers -> pixel rows"""
        return [[self.get(row[x // 8], x % 8, y) for x in range(8 * len(row))] for row in rows for y in range(8)]

    def write(self, rows, px):
        for r, row in enumerate(rows):
            for c, ti in enumerate(row):
                for y in range(8):
                    for x in range(8):
                        self.put(ti, x, y, px[r * 8 + y][c * 8 + x])


def glyphs(text, font):
    out = []
    for ch in text:
        g = font[ch]
        if font is C9 and len(g) == 7:
            g = g[:2] + g[1:6] + g[5:]          # 9 rows
        out.append(g)
    return out


def ink(px, text, font, y0, ink_c, x0=0, x1=None, shadow=None, edge=None):
    """Draw text centred between x0 and x1; shadow: colour right and below, edge: colour left of each stroke."""
    x1 = len(px[0]) if x1 is None else x1
    gs = glyphs(text, font)
    w = sum(len(g[0]) + 1 for g in gs) - 1
    x = x0 + (x1 - x0 - w) // 2
    assert x >= x0, f"{text!r}: {w} px in {x1 - x0}"
    on = set()
    for g in gs:
        for r, row in enumerate(g):
            for k, v in enumerate(row):
                if v == "#":
                    on.add((x + k, y0 + r))
        x += len(g[0]) + 1
    for (a, b) in on:
        if shadow is not None:
            for da, db in ((1, 0), (0, 1), (1, 1)):
                if (a + da, b + db) not in on:
                    px[b + db][a + da] = shadow
        if edge is not None and (a - 1, b) not in on:
            px[b][a - 1] = edge
    for (a, b) in on:
        px[b][a] = ink_c


def strips(t, rom, patches):
    tmpl = t.grid([[EMPTY[0][0]] + [EMPTY[0][1]] * 4 + [EMPTY[0][2]],
                   [EMPTY[1][0]] + [EMPTY[1][1]] * 4 + [EMPTY[1][2]]])
    for text, at in STRIPS:
        rows = [list(struct.unpack_from("<6H", rom, at + 16 * h)) for h in (0, 1)]
        if text == "AERO TUNE":                         # its end tiles were strip 1's
            for h in (0, 1):
                n = t.new()
                rows[h][5] = (rows[h][5] & 0xFC00) | n
                patches.append((at + 16 * h + 10, rows[h][5]))
        px = [r[:] for r in tmpl]
        ink(px, text, C9, 3, 9, 2, 46)
        t.write([[e & 0x3FF for e in r] for r in rows], px)


def tags(t):
    for text, top, bot in TAGS:
        px = t.grid([top, bot])
        bg = range(3, 8)                                # the face's gradient; letters and their edges are not
        for y in range(3, 14):                          # the gradient runs along x + y: fill along the diagonal
            for x in range(2, 20):
                if px[y][x] not in bg:
                    for d in range(1, 12):
                        for xx, yy in ((x + d, y - d), (x - d, y + d)):
                            if 2 <= yy < 14 and 2 <= xx < 20 and px[yy][xx] in bg:
                                px[y][x] = px[yy][xx]
                                break
                        else:
                            continue
                        break
                    else:                               # none on the diagonal: the nearest on the left
                        px[y][x] = next(px[y][xx] for xx in range(x - 1, 0, -1) if px[y][xx] in bg)
            for x in (1, 20, 21):                       # the rims: strokes that reached them
                if px[y][x] in (0, 1, 8, 9, 0xA) and not (x == 21 and px[y][x] == 1):
                    px[y][x] = px[y - 1][x]
        ink(px, text, C9, 4, 0xA, 2, 20, shadow=1)
        t.write([top, bot], px)


def icons(t, rom, patches):
    bg = t.grid([ICON_BG])
    for k, text in LABELS.items():
        at = ICONS + 18 * k
        ents = struct.unpack_from("<3H", rom, at)
        row = [t.new() for _ in range(3)]
        px = [r[:] for r in bg]
        ink(px, text, C5, 3, 5, 2, 22)
        t.write([row], px)
        for c in range(3):
            patches.append((at + 2 * c, (ents[c] & 0xFC00) | row[c]))
    px = [r[:] for r in bg]
    ink(px, "NORM", C5, 3, 5, 2, 22)
    t.write([NORMAL_TYRE], px)


def header(t):
    for text, top, bot in HEADER:
        px = [[int(PATTERN[(y - 2) % 4][x % 4], 16) for x in range(16)] for y in range(16)]
        top_px = t.grid([top])
        px[0], px[1] = top_px[0], top_px[1]             # the box's top edge
        if text:
            ink(px, text, C9, 5, 0xF, 0, 16, shadow=9)
        t.write([top, bot], px)


def build(rom):
    data, _ = gfx2.lzss_decode(rom, SRC)
    t = Tiles(data)
    patches = []
    strips(t, rom, patches)
    tags(t)
    icons(t, rom, patches)
    header(t)
    assert len(t.t) // 32 <= MAX_TILES
    return bytes(t.t), patches


def main():
    rom = ROM.read_bytes()
    data, patches = build(rom)
    packed = gfx2.lzss_encode(data, rom[SRC])
    assert bytes(gfx2.lzss_decode(packed + b"\0" * 8, 0)[0]) == data
    assert DEST + len(packed) <= DEST_END
    lines = ["; generated by tools/cardmode.py: VS Card Mode screen in English (sys2 #77 + $E1 tables)", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfxcardmode.bin\"",
             f"org ${0xC00000 | GTABLE + 6 * IDX:06X} : dl ${DEST:06X}    ; entry {IDX} source"]
    lines += [f"org ${0xC00000 | at:06X} : dw ${v:04X}" for at, v in patches]
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "gfxcardmode.bin").write_bytes(packed)
    (ROOT / "asm" / "gen" / "cardmode.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"cardmode: {len(data) // 32} tiles, {len(packed)} bytes at ${DEST:06X}")
    if "--png" in sys.argv:
        from PIL import Image
        im = Image.new("L", (128, len(data) // 32 // 16 * 8 + 8))
        tt = Tiles(data)
        for ti in range(len(data) // 32):
            for y in range(8):
                for x in range(8):
                    im.putpixel((ti % 16 * 8 + x, ti // 16 * 8 + y), tt.get(ti, x, y) * 16)
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(sys.argv[sys.argv.index("--png") + 1])


if __name__ == "__main__":
    main()
