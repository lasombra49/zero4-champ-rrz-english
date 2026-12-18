"""VS mode Ranking pages in English: the page titles and the course line.

    python3 -X utf8 tools/vsrank.py [--png OUT]   -> build/gfxvsrank.bin + asm/gen/vsrank.asm (run by build.py)

System-1 LZ block #74 ($C2:4A50, 256 4bpp tiles, VRAM word 0) holds the ranking's lettering as pieces the code
puts together per page (tilemap rows 2-3 and 6; tile t on top, t + $10 below):
  title  ゼロ[$60-$62] ヨ[$63-$64] or セ[$6A-$6B] ン[$65] ラップ[$66-$69] or 最高速[$6C-$6F] + TOP.5
  course ドライ = $88 $89 $9B, ウエット = $96-$99, アイス = $9A $9B $8B, then コース = $8A $87 $8B
The course rows come from templates in block #75 ($C2:5C60, u16 map entries, words 1060 / 1067 / 1074); as ス and
イ are shared, the templates are rewritten to [blank, word, word, blank, COURSE x 3] with the words on their own
tiles: DRY $88 $89, WET $96 $97, ICE $9A $9B, COURSE $8A $87 $8B. Title pieces (kept as the code combines them):
"0-" + "400" / "1000" + "M" + "TIME" / "SPEED" -> 0-400M TIME, 0-1000M SPEED...
Title lettering is colour 6 with a colour-E shadow on C (as the original); the course line colour 9 over C.
The new blocks go to $FD:0000 and table entries 74 / 75 point there.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402
import vsplates  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
TABLE = 0x050000
IDX = 74
DEST, DEST_END = 0xFD0000, 0xFD4000
FONT = dict(vsplates.C9)
FONT.update({"0": [".#.", "#.#", "#.#", "#.#", "#.#", "#.#", ".#."], "1": [".#", "##", ".#", ".#", ".#", ".#", ".#"],
             "4": ["..#", ".##", "#.#", "#.#", "###", "..#", "..#"], "-": ["..", "..", "..", "##", "..", "..", ".."],
             "Y": ["#.#", "#.#", "#.#", ".#.", ".#.", ".#.", ".#."], "W": ["#...#", "#...#", "#.#.#", "#.#.#",
                                                                         "#.#.#", "##.##", "#...#"]})
TITLE = [((0x60, 0x61, 0x62), "0-", "r"), ((0x63, 0x64), "400", "c"), ((0x6A, 0x6B), "1000", "c"),
         ((0x65,), "M", "l"), ((0x66, 0x67, 0x68, 0x69), "TIME", "c"), ((0x6C, 0x6D, 0x6E, 0x6F), "SPEED", "c")]
COURSE = [((0x88, 0x89), "DRY", "c"), ((0x96, 0x97), "WET", "c"), ((0x9A, 0x9B), "ICE", "c"),
          ((0x8A, 0x87, 0x8B), "COURSE", "c")]
MAP_IDX = 75                         # $C2:5C60: the ranking's tilemap templates (u16 entries)
TEMPLATES = {1060: (0x401, 0x488, 0x489, 0x401, 0x48A, 0x487, 0x48B),     # DRY COURSE (was ドライ コース)
             1067: (0x401, 0x496, 0x497, 0x401, 0x48A, 0x487, 0x48B),     # WET COURSE
             1074: (0x401, 0x49A, 0x49B, 0x401, 0x48A, 0x487, 0x48B)}     # ICE COURSE


DEFAULT_NAME = "KING"      # チャンプ ("Champ"); a record name holds 4 characters


def mkfont_code(ch):
    import mkfont
    if ch == "I":        # the ranking draws names in fixed 8 px cells: the cropped VWF "I" sat at the cell's left
        return next(c for c, src in mkfont.FIXED.items() if src == mkfont.REUSE["I"])   # edge ("KI NG"); use the centred copy
    return mkfont.REUSE[ch]


def block(d, idx):
    o = TABLE + 6 * idx
    return bytearray(lz.decompress(d, (d[o + 2] & 0x3F) << 16 | d[o + 1] << 8 | d[o])[0])


def put(t, ti, x, y, v):
    for p in range(4):
        i = ti * 32 + (p // 2) * 16 + 2 * y + (p & 1)
        t[i] = (t[i] & ~(1 << (7 - x)) & 0xFF) | (((v >> p) & 1) << (7 - x))


def glyph_rows(ch):
    g = FONT[ch]
    return g[:2] + g[1:6] + g[5:] if len(g) == 7 else g


def paint(t, tiles, text, align, bg, ink, shade=None, y0=3, rows=16):
    """Fill the tiles (left to right; rows=16: each with its +$10 bottom, rows=8: one tile row) with bg, then
    draw text (9-row capitals; the 5-row ones of tools/vsplates.py when rows=8)."""
    w = len(tiles) * 8
    px = [[bg] * w for _ in range(16)]
    glyphs = [glyph_rows(c) if rows == 16 else vsplates.C5[c] for c in text]
    tw = sum(len(g[0]) + 1 for g in glyphs) - 1 if glyphs else 0
    x = {"l": 0, "c": (w - tw) // 2, "r": w - tw - 1}[align]
    assert x >= 0 and x + tw <= w, f"{text!r} in {w} px"
    ink_at = set()
    for g in glyphs:
        for r, row in enumerate(g):
            for k, v in enumerate(row):
                if v == "#":
                    ink_at.add((x + k, y0 + r))
        x += len(g[0]) + 1
    if shade is not None:
        for (a, b) in ink_at:
            for da, db in ((1, 0), (0, 1)):
                if (a + da, b + db) not in ink_at and a + da < w and b + db < 16:
                    px[b + db][a + da] = shade
    for (a, b) in ink_at:
        px[b][a] = ink
    for i, ti in enumerate(tiles):
        for y in range(rows):
            for xx in range(8):
                put(t, ti + (0x10 if y >= 8 else 0), xx, y % 8, px[y][i * 8 + xx])


def build(rom):
    t = block(rom, IDX)
    for tiles, text, align in TITLE:
        paint(t, tiles, text, align, 0xC, 6, 0xE)
    for tiles, text, align in COURSE:
        paint(t, tiles, text, align, 0xC, 9, 0xF, 1, rows=8)
    m = block(rom, MAP_IDX)
    for w, ents in TEMPLATES.items():
        struct.pack_into("<7H", m, 2 * w, *ents)
    return bytes(t), bytes(m)


def main():
    rom = ROM.read_bytes()
    blob, addr = bytearray(), DEST
    lines = ["; generated by tools/vsrank.py: VS ranking titles / course line (sys1 #74 / #75)", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfxvsrank.bin\""]
    for idx, data in zip((IDX, MAP_IDX), build(rom)):
        packed = lz.compress(data)
        assert lz.decompress(packed + b"\0" * 8, 0)[0] == data
        lines.append(f"org ${0xC00000 | TABLE + 6 * idx:06X} : db ${addr & 0xFF:02X},${addr >> 8 & 0xFF:02X},"
                     f"${addr >> 16:02X}")
        blob += packed
        addr += len(packed)
    assert addr <= DEST_END
    packed = blob
    # default record holder name (4 chars, game code - 6), written into fresh battery RAM by $C2:F8BF
    name = [mkfont_code(c) - 6 for c in DEFAULT_NAME]
    lines.append(f"org $C2F8C0 : dw ${name[1] << 8 | name[0]:04X}")
    lines.append(f"org $C2F8C6 : dw ${name[3] << 8 | name[2]:04X}")
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "gfxvsrank.bin").write_bytes(packed)
    (ROOT / "asm" / "gen" / "vsrank.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"vsrank: {len(packed)} bytes at ${DEST:06X}")


if __name__ == "__main__":
    main()
