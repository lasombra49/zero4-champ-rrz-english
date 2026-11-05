"""Race setup tuning icons: katakana labels -> SUPER / HYPER / INT-C / SLICK / STOCK (D20).
    python -X utf8 tools/setupicons.py [--png OUT]   -> asm/gen/setupicons.asm (run by build.py)

Block 0x171D5E (4bpp, 256 tiles, 16 per row) holds 12 icons of 32x32 (icon i = tiles (i//4)*64 + (i%4)*4, 4x4,
row stride 16), copied piecewise into OBJ VRAM for the race setup screen (seen in the license / finale races,
sprites at x 160 / 224, y 55, palette 1): S, M, B turbos, スーパー (supercharger), ハイパー (hypercharger),
インタ-C (intercooler), 4MT, 6MT, AUTO, スリック (slick tyres), 5MT, ノーマル (stock tyres). Labels are 5 rows of
ink 7 on ground 6 (AUTO / 5MT style); the katakana icons have a cut top-left corner, so the label goes in rows 3-7
from column 4 (19 px): five 3x5 capitals with 1 px gaps."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import z4gfx  # noqa: E402

BLOCK = 0x171D5E
LABELS = {3: "SUPER", 4: "HYPER", 5: "INT-C", 9: "SLICK", 13: "STOCK"}
# icon -> (font, top row): SUPER / HYPER small in rows 4-7; INT-C (square box, no cut corner) raised to rows 2-6
# so it clears its intercooler art at row 9; SLICK / STOCK art starts at row 11, rows 4-8 leave two free rows
LAYOUT = {3: ("F34", 4), 4: ("F34", 4), 5: ("F35", 2), 9: ("F35", 4), 13: ("F35", 4)}
F35 = {
    "S": ["###", "#..", "###", "..#", "###"], "U": ["#.#", "#.#", "#.#", "#.#", "###"],
    "P": ["###", "#.#", "###", "#..", "#.."], "E": ["###", "#..", "##.", "#..", "###"],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"], "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."], "I": ["###", ".#.", ".#.", ".#.", "###"],
    "N": ["##.", "#.#", "#.#", "#.#", "#.#"], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "-": ["...", "...", "###", "...", "..."], "C": ["###", "#..", "#..", "#..", "###"],
    "L": ["#..", "#..", "#..", "#..", "###"], "K": ["#.#", "#.#", "##.", "#.#", "#.#"],
    "O": ["###", "#.#", "#.#", "#.#", "###"], "A": ["###", "#.#", "###", "#.#", "#.#"],
    "B": ["##.", "#.#", "##.", "#.#", "##."], "G": ["###", "#..", "#.#", "#.#", "###"],
}
# 3x4 capitals for SUPER / HYPER: their charger art starts at row 9, so the label must end by row 7 (one free
# row), and the cut corner + right border leave no room to start higher with 5-row letters (user review)
F34 = {
    "S": [".##", "#..", "..#", "##."], "U": ["#.#", "#.#", "#.#", "###"], "P": ["###", "#.#", "###", "#.."],
    "E": ["##", "##", "#.", "##"], "R": ["##.", "#.#", "##.", "#.#"], "H": ["#.#", "###", "#.#", "#.#"],
    "Y": ["#.#", "#.#", ".#.", ".#."],
}   # E is 2 wide: SUPER / HYPER take 18 px from column 4, clear of the corner (a rounded H read badly)
# Driving-school pedal panel: block 0x1809FD (OBJ tiles from 0, 16 per row), sprites $040 (32x32) + $044 / $064
# (16x16) = 48x32 px from tile $040: three pedals with vertical katakana クラッチ / ブレーキ / アクセル.
# English runs down each pedal, rotated 90 degrees clockwise (3x5 capitals, 4 rows per letter).
PEDAL_BLOCK = 0x1809FD
PEDALS = [("CLUTCH", range(4, 14), 0xE, 0xF), ("BRAKE", range(19, 29), 0xB, 0xC), ("GAS", range(34, 44), 0x8, 0x9)]
PEDAL_ROWS = range(4, 26)   # in game the pedals' row 26+ can drop out (busy sprite line; QA round 2 saw CLUTCH's
                            # H cut), so labels end at row 25; a narrow L (PEDAL_L) makes CLUTCH 22 rows
PEDAL_L = ["#.", "#.", "#.", "#.", "##"]
INK, GROUND, X0, Y0 = 7, 6, 3, 4   # rows 4-8 from column 3: a free column before the cut corner and before the
                                   # right border (rows 3-7 from column 4 ran into the border, user review)


def get4(d, t):
    o = t * 32
    return [[((d[o + 2 * y] >> (7 - x)) & 1) | (((d[o + 2 * y + 1] >> (7 - x)) & 1) << 1)
             | (((d[o + 16 + 2 * y] >> (7 - x)) & 1) << 2) | (((d[o + 17 + 2 * y] >> (7 - x)) & 1) << 3)
             for x in range(8)] for y in range(8)]


def put4(d, t, px8):
    o = t * 32
    for y in range(8):
        for plane in range(4):
            d[o + (plane >> 1) * 16 + 2 * y + (plane & 1)] = sum(((px8[y][x] >> plane) & 1) << (7 - x)
                                                                 for x in range(8))


def base(i):
    return (i // 4) * 64 + (i % 4) * 4


def icon_get(d, i):
    return [sum((get4(d, base(i) + (y // 8) * 16 + c)[y % 8] for c in range(4)), []) for y in range(32)]


def icon_put(d, i, px):
    for ty in range(4):
        for tx in range(4):
            put4(d, base(i) + ty * 16 + tx, [r[tx * 8:tx * 8 + 8] for r in px[ty * 8:ty * 8 + 8]])


def build(rom):
    d = bytearray(z4gfx.decompress(rom, BLOCK)[0])
    assert len(d) == 0x2000
    for i, word in LABELS.items():
        px = icon_get(d, i)
        for y in range(1, 9):                       # wipe the katakana (ink 5/7/8/9; dakuten reach row 1),
                                                    # keep the corner (6/D) and border (C)
            for x in range(1, 23):
                if px[y][x] in (1, 5, 7, 8, 9):     # 1: two dark katakana pixels left on HYPER (user review)
                    px[y][x] = GROUND
        font, y0 = LAYOUT[i]
        x0 = X0 + 1 if font == "F34" else X0
        font = F34 if font == "F34" else F35
        assert x0 + sum(len(font[ch][0]) + 1 for ch in word) - 1 <= 22, f"icon {i}: {word} reaches the border"
        assert all(px[y0 + len(font["H"])][x] == GROUND for x in range(1, 23)), f"icon {i}: no free row below"
        x = x0
        for ch in word:
            for gy, row in enumerate(font[ch]):
                for gx, c in enumerate(row):
                    if c == "#":
                        assert px[y0 + gy][x + gx] == GROUND, f"icon {i}: {word} hits the frame"
                        px[y0 + gy][x + gx] = INK
            x += len(font[ch][0]) + 1
        if px[y0][x0] == INK and px[y0][x0 - 1] not in (GROUND, INK):
            px[y0][x0] = GROUND     # the cut corner's edge is right of it at row 4: round the first letter's
                                    # top-left so they don't touch (QA round 4: STOCK's S)
        icon_put(d, i, px)
    return bytes(d)


def panel_get(d):
    return [sum((get4(d, 0x40 + (y // 8) * 16 + c)[y % 8] for c in range(6)), []) for y in range(32)]


def build_pedals(rom):
    d = bytearray(z4gfx.decompress(rom, PEDAL_BLOCK)[0])
    px = panel_get(d)
    for word, cols, ground, ink in PEDALS:
        for y in range(4, 28):                 # erase the katakana over the whole face
            for x in cols:
                if px[y][x] == ink:
                    px[y][x] = ground
        frame = px[28][cols.start]             # チ's tail reaches the blue pedal's frame row (QA round 3)
        for x in cols:
            if px[28][x] == ink:
                px[28][x] = frame
        glyphs = [PEDAL_L if ch == "L" else F35[ch] for ch in word]
        n = sum(len(g[0]) for g in glyphs) + len(glyphs) - 1
        assert n <= len(PEDAL_ROWS), f"{word} needs {n} rows"
        y = PEDAL_ROWS.start + (len(PEDAL_ROWS) - n) // 2
        x0 = cols.start + (len(cols) - 5) // 2
        for g in glyphs:                       # rotate clockwise: glyph (gx, gy) -> (x0 + 4 - gy, y + gx)
            for gy, row in enumerate(g):
                for gx, c in enumerate(row):
                    if c == "#":
                        px[y + gx][x0 + 4 - gy] = ink
            y += len(g[0]) + 1
    for ty in range(4):
        for tx in range(6):
            put4(d, 0x40 + ty * 16 + tx, [r[tx * 8:tx * 8 + 8] for r in px[ty * 8:ty * 8 + 8]])
    return bytes(d)


PEDAL_FILE, PEDAL_PTR = 0x18097B, 0x053985   # file = u8, u8 palette count (4), palettes, block; one pointer
RELOC, RELOC_END = 0x2FD800, 0x2FE800         # $5F:D800, used only when a block outgrows its slot


def block_asm(rom, block, data, what, file=None, ptr=None):
    end = z4gfx.decompress(rom, block)[2]
    new = z4gfx.compress(data, rom[block:block + 2])
    assert z4gfx.decompress(new)[0] == data
    cpu = lambda off: ((off >> 15) << 16) | 0x8000 | (off & 0x7FFF)
    if len(new) <= end - block:
        body, lines = new, [f"; {what}: block {end - block} -> {len(new)} B", f"org ${cpu(block):06X}"]
    else:
        assert file is not None, f"{what} block grew: {len(new)} > {end - block} (relocation not written)"
        body = rom[file:block] + new
        assert RELOC + len(body) <= RELOC_END, f"{what}: no room at $5F:D800"
        lines = [f"; {what}: block {end - block} -> {len(new)} B, file moved to ${cpu(RELOC):06X}",
                 f"org ${cpu(ptr):06X} : dl ${cpu(RELOC):06X}", f"org ${cpu(RELOC):06X}"]
    return lines + ["db " + ",".join(f"${b:02X}" for b in body[i:i + 32]) for i in range(0, len(body), 32)]


def main(png=None):
    rom = z4gfx.ROM.read_bytes()
    data = build(rom)
    pedals = build_pedals(rom)
    lines = ["; generated by tools/setupicons.py"] + block_asm(rom, BLOCK, data, "race setup icon labels") + \
        block_asm(rom, PEDAL_BLOCK, pedals, "driving-school pedal labels", PEDAL_FILE, PEDAL_PTR)
    (ROOT / "asm" / "gen" / "setupicons.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("; ".join(ln[2:] for ln in lines if ln.startswith("; ") and ":" in ln))
    if png:
        from PIL import Image
        pal = {0: (0, 0, 40), 5: (20, 20, 60), 6: (60, 80, 200), 7: (10, 10, 30), 9: (200, 200, 220),
               12: (140, 140, 160), 13: (100, 100, 130)}
        shown = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13]
        img = Image.new("RGB", (len(shown) * 34, 32))
        for k, i in enumerate(shown):
            for y, row in enumerate(icon_get(bytearray(data), i)):
                for x, v in enumerate(row):
                    img.putpixel((k * 34 + x, y), pal.get(v, (v * 16, v * 16, v * 16)))
        img.resize((img.width * 3, 96), Image.NEAREST).save(png)
        ped = Image.new("RGB", (48, 32))
        for y, row in enumerate(panel_get(bytearray(pedals))):
            for x, v in enumerate(row):
                ped.putpixel((x, y), {0xE: (40, 60, 220), 0xF: (230, 230, 255), 0xB: (200, 180, 30),
                                      0xC: (40, 30, 0), 0x8: (200, 30, 30), 0x9: (255, 220, 220)}.get(v, (v * 16,) * 3))
        ped.resize((288, 192), Image.NEAREST).save(png.replace(".png", "_pedals.png"))
        print(png)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None)
