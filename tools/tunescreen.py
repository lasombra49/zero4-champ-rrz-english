"""Tune screen (Look at Car / pits) in English: the car-name plates and the six tune buttons.

    python3 -X utf8 tools/tunescreen.py [--png OUT]   -> build/gfxtune.bin + asm/gen/tunescreen.asm (run by build.py)

System-2 block 665 ($DF:BA27, LZSS, 16384 B = 512 4bpp tiles, VRAM word $3000 = BG2 tiles in mode 3) holds:
- a glyph sheet for the car names, 8x16 letters as top/bottom tile pairs (single colour 5): katakana in tiles
  $01-$33 and the Latin set the original needed (G T F O U R M P X S Z N W E 2 3 4 7 -). Each car's name is a
  2 x 16 tilemap of $2000 | tile at $D1:E704 + 64 * car (16 cars, pointers $D1:E6E4, drawn at VRAM $7822 /
  $7842 by $D0:D059). The names are rewritten in capitals; the Latin pairs the original had are kept, the new
  letters are drawn from the dialogue font's capitals (the same typeface) into the freed katakana slots.
- the six tune buttons, 48 x 16 px each as 6 x 2 tiles at $11A-$161 (row 1: $11A-$125 / $126-$131 ...),
  a grey gradient (colours 1-7, F by row) with the label in the darker colour of each row (bg + 5, F -> D).
  Labels are redrawn with a condensed 3-px capital font (5 px for M and W).
The new block goes to $FE:8000 and entry 665 points there.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx2  # noqa: E402
import mkfont  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
GTABLE = 0x140000
ENTRY = 665
DEST = 0xFE8000
NAMES = 0x11E704
KEEP_TILES = {0x27, 0x33, 0x0A, 0x31, 0x30}   # used by the static map / the ZERO4 4 / the dash
# the original's Latin letters: char -> (top, bottom)
LATIN = {"G": (0x49, 0x57), "T": (0x48, 0x56), "F": (0x47, 0x55), "O": (0x34, 0x3F), "U": (0x4E, 0x5B),
         "R": (0x4D, 0x5A), "M": (0x4F, 0x5C), "2": (0x36, 0x40), "3": (0x37, 0x41), "P": (0x4A, 0x55),
         "X": (0x4B, 0x58), "S": (0x4C, 0x59), "Z": (0x50, 0x5D), "N": (0x51, 0x5E), "W": (0x52, 0x5F),
         "7": (0x3B, 0x44), "-": (0x00, 0x31), "E": (0x47, 0x60), " ": (0x00, 0x00)}
CARS = ["CELICA GT-FOUR", "MR2 GT", "SUPRA RZ", "R32 SKYLINE GT-R", "R33 SKYLINE GT-R", "FTO GPX",
        "LANCER EVO III", "GTO TWIN TURBO", "EFINI RX-7", "EUNOS COSMO", "NSX-R", "IMPREZA WRX", "LEGACY RS",
        None, "ECLIPSE", "FUNNY CAR"]                # 13 = ZERO4 (already Latin, kept)
BUTTONS = ["BORE-UP", "ECU TUNE", "PORT POLISH", "AERO TUNE", "WEIGHT CUT", "TCS"]
BTILE0 = 0x11A
# condensed capitals, rows top first ('#' ink)
C3 = {
    "A": [".#.", "#.#", "#.#", "###", "#.#", "#.#", "#.#"], "B": ["##.", "#.#", "#.#", "##.", "#.#", "#.#", "##."],
    "C": [".##", "#..", "#..", "#..", "#..", "#..", ".##"], "E": ["###", "#..", "#..", "##.", "#..", "#..", "###"],
    "G": [".##", "#..", "#..", "#.#", "#.#", "#.#", ".##"], "H": ["#.#", "#.#", "#.#", "###", "#.#", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"], "L": ["#..", "#..", "#..", "#..", "#..", "#..", "###"],
    "N": ["#..#", "##.#", "##.#", "#.##", "#.##", "#..#", "#..#"], "O": [".#.", "#.#", "#.#", "#.#", "#.#", "#.#", ".#."],
    "P": ["##.", "#.#", "#.#", "##.", "#..", "#..", "#.."], "R": ["##.", "#.#", "#.#", "##.", "#.#", "#.#", "#.#"],
    "S": [".##", "#..", "#..", ".#.", "..#", "..#", "##."], "T": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "#.#", "#.#", ".#."], "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "-": ["...", "...", "...", "###", "...", "...", "..."], " ": ["."],
    "F": ["###", "#..", "#..", "##.", "#..", "#..", "#.."],
}
DARK = {1: 1, 2: 2, 3: 3, 4: 9, 5: 0xA, 6: 0xB, 7: 0xC, 0xF: 0xD}
GRAD = [3, 4, 5, 6, 7, 7, 0xF, 7, 6, 5, 5, 4, 3, 2, 1, 0]     # button background colour by row (rows 1-11 redrawn)


def get(d, t, x, y):
    o = t * 32
    return sum(((d[o + (p // 2) * 16 + 2 * y + (p & 1)] >> (7 - x)) & 1) << p for p in range(4))


def put(d, t, x, y, v):
    o = t * 32
    for p in range(4):
        i = o + (p // 2) * 16 + 2 * y + (p & 1)
        d[i] = (d[i] & ~(1 << (7 - x)) & 0xFF) | (((v >> p) & 1) << (7 - x))


def letter_tiles(rom, d, need):
    """New letters (not in LATIN) -> (top, bottom), drawn from the dialogue font's original capitals."""
    used = {t for pair in LATIN.values() for t in pair} | KEEP_TILES
    free = [t for t in range(0x01, 0x34) if t not in used]
    out = {}
    for ch in sorted(need):
        top, bot = free.pop(0), free.pop(0)
        g = mkfont.glyph(rom, mkfont.REUSE[ch])      # 16 rows, MSB left, capitals rows 1-12
        for t in (top, bot):
            for y in range(8):
                for x in range(8):
                    put(d, t, x, y, 0)
        for y in range(16):
            for x in range(8):
                if g[y] & (0x80 >> x):
                    put(d, top if y < 8 else bot, x, y % 8, 5)
        out[ch] = (top, bot)
    return out


def button(d, k, label):
    """Redraw button k (0-5) with label, keeping its frame and gradient."""
    row, col = divmod(k, 2)
    tiles = [[BTILE0 + row * 24 + r * 12 + col * 6 + c for c in range(6)] for r in range(2)]
    bg = GRAD
    for y in range(1, 15):
        for x in range(1, 47):
            put(d, tiles[y // 8][x // 8], x % 8, y % 8, bg[y])
    w = sum(len(C3[ch][0]) + 1 for ch in label) - 1
    x0, y0 = (48 - w) // 2, 2
    assert x0 >= 3, f"button {label!r}: {w} px"
    for ch in label:
        rows = C3[ch]
        if len(rows) == 7:                    # 7 -> 9 rows (rows 1 and 5 doubled): taller over the highlight
            rows = rows[:2] + rows[1:6] + rows[5:]
        for y, r in enumerate(rows):
            for x, p in enumerate(r):
                if p == "#":
                    yy, xx = y0 + y, x0 + x
                    put(d, tiles[yy // 8][xx // 8], xx % 8, yy % 8, DARK[bg[yy]])
        x0 += len(rows[0]) + 1


def efi_button(d):
    """The Super EFI button (6 x 2 tiles $106-$10B / $111-$116): flat colour A, raised letters (C) with a
    colour-9 shadow below right, like the original's."""
    tiles = [[0x106 + c for c in range(6)], [0x111 + c for c in range(6)]]
    at = lambda x, y: (tiles[y // 8][x // 8], x % 8, y % 8)
    for y in range(3, 14):
        for x in range(3, 46):
            put(d, *at(x, y), 0xA)
    label = "SUPER EFI"
    w = sum(len(C3[ch][0]) + 1 for ch in label) - 1
    x0, y0 = (48 - w) // 2, 4
    ink = set()
    for ch in label:
        rows = C3[ch]
        rows = rows[:2] + rows[1:6] + rows[5:] if len(rows) == 7 else rows
        for y, r in enumerate(rows):
            for x, p in enumerate(r):
                if p == "#":
                    ink.add((x0 + x, y0 + y))
        x0 += len(rows[0]) + 1
    for x, y in ink:
        if (x + 1, y + 1) not in ink:
            put(d, *at(x + 1, y + 1), 9)
    for x, y in ink:
        put(d, *at(x, y), 0xC)


ICON_ENTRY = 669     # $DF:E1B5, OBJ tiles (VRAM word $6000): the part icons, 24 x 24 px, 4-tile pitch
ICONS = {0x0C: "SUPER", 0x40: "HYPER", 0x44: "INTER", 0x80: "NORM", 0x84: "SLICK", 0x88: "RAIN", 0x8C: "STUD"}
# 3 x 5 capitals for the icon labels
C5 = {"S": ["###", "#..", "###", "..#", "###"], "U": ["#.#", "#.#", "#.#", "#.#", "###"],
      "P": ["###", "#.#", "###", "#..", "#.."], "E": ["###", "#..", "##.", "#..", "###"],
      "R": ["##.", "#.#", "##.", "#.#", "#.#"], "H": ["#.#", "#.#", "###", "#.#", "#.#"],
      "Y": ["#.#", "#.#", ".#.", ".#.", ".#."], "I": ["###", ".#.", ".#.", ".#.", "###"],
      "N": ["#..#", "##.#", "#.##", "#..#", "#..#"], "T": ["###", ".#.", ".#.", ".#.", ".#."],
      "O": ["###", "#.#", "#.#", "#.#", "###"], "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
      "L": ["#..", "#..", "#..", "#..", "###"], "C": ["###", "#..", "#..", "#..", "###"],
      "K": ["#.#", "#.#", "##.", "#.#", "#.#"], "A": ["###", "#.#", "###", "#.#", "#.#"],
      "D": ["##.", "#.#", "#.#", "#.#", "##."]}


def icon_labels(d):
    """Part icons: the label band (rows 1-7 of the top tile row, x 1-22) redrawn: colour 6, letters colour 4,
    on rows 3-7, right-aligned to x 22 (the super/hyper icons have a cut corner at the top left)."""
    for base, label in ICONS.items():
        at = lambda x, y: (base + x // 8, x % 8, y)
        corner = get(d, base, 0, 1) == 0          # cut-corner icons are transparent at (0, 1)
        for y in range(1, 8):
            for x in range(1, 23):
                if not (corner and x + y < 8):        # keep the diagonal edge
                    put(d, *at(x, y), 6)
        w = sum(len(C5[ch][0]) + 1 for ch in label) - 1
        x0 = 23 - w if corner else (24 - w) // 2
        assert x0 >= (4 if corner else 1), label
        for ch in label:
            for y, r in enumerate(C5[ch]):
                for x, p in enumerate(r):
                    if p == "#":
                        put(d, *at(x0 + x, 3 + y), 4)
            x0 += len(C5[ch][0]) + 1


def build(rom):
    src = struct.unpack_from("<I", rom, GTABLE + 6 * ENTRY)[0] & 0xFFFFFF
    data, _ = gfx2.lzss_decode(rom, src & 0x3FFFFF)
    d = bytearray(data)
    need = {ch for name in CARS if name for ch in name} - set(LATIN)
    glyphs = {**LATIN, **letter_tiles(rom, d, need)}
    maps = []
    for car, name in enumerate(CARS):
        if name is None:
            maps.append(None)
            continue
        assert len(name) <= 16, name
        x0 = (16 - len(name)) // 2
        top = [0x2000] * 16
        bot = [0x2000] * 16
        for i, ch in enumerate(name):
            t, b = glyphs[ch]
            top[x0 + i], bot[x0 + i] = 0x2000 | t, 0x2000 | b
        maps.append(top + bot)
    for k, label in enumerate(BUTTONS):
        button(d, k, label)
    efi_button(d)
    return src, bytes(d), maps


def main():
    rom = ROM.read_bytes()
    src, d, maps = build(rom)
    packed = gfx2.lzss_encode(d, rom[src & 0x3FFFFF])
    back, _ = gfx2.lzss_decode(packed + b"\0" * 8, 0)
    assert bytes(back) == d, "lzss roundtrip"
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "gfxtune.bin").write_bytes(packed)
    lines = ["; generated by tools/tunescreen.py: tune screen car names, buttons, part icons (665/669 -> $FE:8000)",
             "hirom", f"org ${DEST:06X} : incbin \"../../build/gfxtune.bin\"",
             f"org ${0xC00000 | GTABLE + 6 * ENTRY:06X} : dl ${DEST:06X}    ; entry {ENTRY} source"]
    isrc = struct.unpack_from("<I", rom, GTABLE + 6 * ICON_ENTRY)[0] & 0xFFFFFF
    idata = bytearray(gfx2.lzss_decode(rom, isrc & 0x3FFFFF)[0])
    icon_labels(idata)
    ipacked = gfx2.lzss_encode(bytes(idata), rom[isrc & 0x3FFFFF])
    assert bytes(gfx2.lzss_decode(ipacked + b"\0" * 8, 0)[0]) == bytes(idata), "lzss roundtrip (icons)"
    (ROOT / "build" / "gfxicons.bin").write_bytes(ipacked)
    iaddr = DEST + len(packed)
    assert iaddr + len(ipacked) <= 0xFF0000
    lines += [f"org ${iaddr:06X} : incbin \"../../build/gfxicons.bin\"",
              f"org ${0xC00000 | GTABLE + 6 * ICON_ENTRY:06X} : dl ${iaddr:06X}    ; entry {ICON_ENTRY} source"]
    packed += ipacked
    for car, m in enumerate(maps):
        if m:
            lines.append(f"org ${0xC00000 | NAMES + 64 * car:06X} : dw " + ",".join(f"${v:04X}" for v in m))
    (ROOT / "asm" / "gen" / "tunescreen.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"tunescreen: {len(packed)} bytes at ${DEST:06X}")
    if "--png" in sys.argv:
        from PIL import Image
        im = Image.new("L", (128, 16 * 16 + 48))
        for car, m in enumerate(maps):
            for i, e in enumerate(m or []):
                t, r, c = e & 0x3FF, i // 16, i % 16
                for y in range(8):
                    for x in range(8):
                        im.putpixel((c * 8 + x, car * 16 + r * 8 + y), get(d, t, x, y) * 16)
        for k in range(6):
            row, col = divmod(k, 2)
            for r in range(2):
                for c in range(6):
                    t = BTILE0 + row * 24 + r * 12 + col * 6 + c
                    for y in range(8):
                        for x in range(8):
                            im.putpixel((col * 50 + c * 8 + x, 256 + row * 16 + r * 8 + y), get(d, t, x, y) * 16)
        im.resize((384, im.height * 3), Image.NEAREST).save(sys.argv[sys.argv.index("--png") + 1])


if __name__ == "__main__":
    main()
