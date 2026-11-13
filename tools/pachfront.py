"""Pachinko card (Minigames mode): the parlor front's neon sign and flower stands in English.

    python3 -X utf8 tools/pachfront.py [--render] [--sheet OUT.png]   -> build/gfxpachfront.bin + asm/gen/pachfront.asm

The front is sys1 #51 (tiles, lz, VRAM $0000, 229 tiles; BG1 and BG2 share them; VRAM tiles $E5-$3FF are free
there) and sys1 #52 (both maps, lz, VRAM $5400: BG1 at $5400, BG2 at $5800).
  BG1 (palette 7, over the sign's stripes): the neon tubes ラッキーパーラー, map rows 2-9 cols 3-28 ->
       LUCKY PARLOR, set in Poppins Bold Italic (OFL; the lettering is kept in git as tools/art/pach_neon.png,
       --render remakes it) and shaded as the tubes: edge 2, 3, 4, core 5, shadow 1 down-right.
  BG2: the stands' paper strips 新装開店 (tiles shared by both stands, map cols 3-4 rows 20-25) -> OPEN, one
       letter per kanji, red B on paper E (tools/luminous.py's 5 x 7 capitals).
New blocks go to $FB:0000; the table entries point there.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx2  # noqa: E402
import lz  # noqa: E402
import luminous  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
TABLE = 0x050000
TILES, MAPS = 51, 52
DEST, DEST_END = 0xFB0000, 0xFB8000
ART = ROOT / "tools" / "art" / "pach_neon.png"
FONT = Path("/usr/share/fonts/truetype/google-fonts/Poppins-BoldItalic.ttf")
NEON = ([("LUCKY", 70, 18), ("PARLOR", 132, 44)], 28, (3, 2, 29, 10))   # lines (text, centre x, y in the box),
                                                                           # font size, map box (c0, r0, c1, r1)
STRIP = (3, 20, 5, 26)                          # map box of the stand strip (cols 3-4, rows 20-25)
OPEN = [("O", 166), ("P", 177), ("E", 188), ("N", 198)]


def entry(rom, idx):
    o = TABLE + 6 * idx
    return 0xC00000 | (rom[o + 2] & 0x3F) << 16 | rom[o + 1] << 8 | rom[o], rom[o + 5], rom[o + 4]


def get(d, t, x, y):
    return sum(((d[t * 32 + (p // 2) * 16 + 2 * y + (p & 1)] >> (7 - x)) & 1) << p for p in range(4))


def put(d, t, x, y, v):
    for p in range(4):
        i = t * 32 + (p // 2) * 16 + 2 * y + (p & 1)
        d[i] = (d[i] & ~(1 << (7 - x)) & 0xFF) | (((v >> p) & 1) << (7 - x))


def tile_bytes(px):
    b = bytearray(32)
    for y in range(8):
        for x in range(8):
            for p in range(4):
                if px[y][x] >> p & 1:
                    b[(p // 2) * 16 + 2 * y + (p & 1)] |= 1 << (7 - x)
    return bytes(b)


def neon_mask():
    from PIL import Image, ImageDraw, ImageFont
    c0, r0, c1, r1 = NEON[2]
    w, h = 8 * (c1 - c0), 8 * (r1 - r0)
    if "--render" in sys.argv or not ART.exists():
        im = Image.new("L", (w, h), 0)
        dr = ImageDraw.Draw(im)
        f = ImageFont.truetype(str(FONT), NEON[1])
        for text, cx, cy in NEON[0]:                 # staggered like the original's two lines
            bb = dr.textbbox((0, 0), text, font=f)
            dr.text((cx - (bb[2] - bb[0]) // 2 - bb[0], cy - (bb[3] - bb[1]) // 2 - bb[1]), text, font=f, fill=255)
        im = im.point(lambda v: 255 if v >= 110 else 0)
        ART.parent.mkdir(exist_ok=True)
        im.save(ART)
    im = Image.open(ART).convert("L")
    return {(x, y) for y in range(h) for x in range(w) if im.getpixel((x, y)) >= 128}, w, h


def neon(tiles, bg1):
    """Redraw the BG1 neon box with new tiles; returns the canvas for --sheet."""
    ink, w, h = neon_mask()
    c0, r0, c1, r1 = NEON[2]

    def depth(p):
        x, y = p
        for d in range(1, 4):
            if any((x + dx, y + dy) not in ink for dx in range(-d, d + 1) for dy in range(-d, d + 1)):
                return d
        return 4
    canvas = {(x, y): 0 for y in range(h) for x in range(w)}
    for (x, y) in ink:
        if (x + 1, y + 1) in canvas and (x + 1, y + 1) not in ink:
            canvas[(x + 1, y + 1)] = 1
    for p in ink:
        canvas[p] = {1: 2, 2: 3, 3: 4, 4: 5}[depth(p)]
    used_elsewhere = {e & 0x3FF for k, e in enumerate(bg1) if not (r0 <= k // 32 < r1 and c0 <= k % 32 < c1)}
    old = {bg1[r * 32 + c] & 0x3FF for r in range(r0, r1) for c in range(c0, c1)} - used_elsewhere
    slots = iter(sorted(old) + list(range(len(tiles) // 32, 0x400)))
    made = {}
    for r in range(r0, r1):
        for c in range(c0, c1):
            px = [[canvas[(8 * (c - c0) + x, 8 * (r - r0) + y)] for x in range(8)] for y in range(8)]
            b = tile_bytes(px)
            if b not in made:
                t = next(slots)
                if t * 32 >= len(tiles):
                    tiles += bytes(t * 32 + 32 - len(tiles))
                tiles[32 * t:32 * t + 32] = b
                made[b] = t
            bg1[r * 32 + c] = 7 << 10 | made[b]
    return canvas


def stands(tiles, bg2):
    c0, r0, c1, r1 = STRIP
    cell = lambda X, Y: bg2[(Y // 8) * 32 + X // 8]
    for Y in range(8 * r0, 8 * r1):
        for X in range(8 * c0, 8 * c1):
            e = cell(X, Y)
            assert not e & 0xC000
            if 25 <= X <= 38 and 165 <= Y <= 205 and get(tiles, e & 0x3FF, X % 8, Y % 8) == 0xB:
                put(tiles, e & 0x3FF, X % 8, Y % 8, 0xE)
    for ch, y0 in OPEN:
        g = luminous.F5[ch]
        for r, line in enumerate(g):
            for k, v in enumerate(line):
                if v == "#":
                    X, Y = 30 + k, y0 + r
                    put(tiles, cell(X, Y) & 0x3FF, X % 8, Y % 8, 0xB)


def build(rom):
    st, ft, vt = entry(rom, TILES)
    sm, fm, vm = entry(rom, MAPS)
    tiles = bytearray(gfx2.sys1_decode(rom, st, ft, vt)[1])
    maps = gfx2.sys1_decode(rom, sm, fm, vm)[1]
    n = len(maps) // 2
    words = list(struct.unpack(f"<{n}H", maps))
    bg1, bg2 = words[:1024], words[1024:]
    stands(tiles, bg2)
    canvas = neon(tiles, bg1)
    assert len(tiles) // 32 <= 0x400
    return bytes(tiles), struct.pack(f"<{n}H", *(bg1 + bg2)), canvas


def main():
    rom = ROM.read_bytes()
    tiles, maps, canvas = build(rom)
    pt, pm = lz.compress(tiles), lz.compress(maps)
    assert lz.decompress(pt + b"\0" * 8, 0)[0] == tiles and lz.decompress(pm + b"\0" * 8, 0)[0] == maps
    assert DEST + len(pt) + len(pm) <= DEST_END
    (ROOT / "build" / "gfxpachfront.bin").write_bytes(pt + pm)
    lines = ["; generated by tools/pachfront.py: pachinko parlor front in English (sys1 #51 tiles, #52 maps)", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfxpachfront.bin\""]
    for idx, a in ((TILES, DEST), (MAPS, DEST + len(pt))):
        lines.append(f"org ${0xC00000 | TABLE + 6 * idx:06X} : db ${a & 0xFF:02X},${a >> 8 & 0xFF:02X},${a >> 16:02X}")
    (ROOT / "asm" / "gen" / "pachfront.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if "--sheet" in sys.argv:
        from PIL import Image
        w = max(x for x, _ in canvas) + 1
        h = max(y for _, y in canvas) + 1
        im = Image.new("L", (w, h))
        for (x, y), v in canvas.items():
            im.putpixel((x, y), v * 50)
        im.resize((w * 4, h * 4), Image.NEAREST).save(sys.argv[sys.argv.index("--sheet") + 1])
    print(f"pachfront: {len(pt) + len(pm)} bytes at ${DEST:06X}")


if __name__ == "__main__":
    main()
