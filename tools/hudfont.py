"""HUD bar above the dialogue box (date / age / ranking / money), English layout (D9, revised 2026-10-28):
    APR 10 | 18 YRS | NO.319 | 2500000 YEN
python tools/hudfont.py -> asm/gen/hud.asm (block data) + asm/gen/hud_months.asm (month letter table).

The HUD block (file 0x09874C, docs/re/graphics.md) decompresses to BG3: bytes 0-0x7FF = the 32x32 tilemap,
then 2bpp tiles $180-$1AF (block tile k = BG3 tiles $100+2k, $101+2k). Label kanji are 16x16 quads: top tiles
t, t+1 and bottom tiles t+10, t+11 (BG3 numbers $181..$194).
- Labels (palette 1, white stroke = colour 2, outline colour 1 left/right only, as the game's kanji):
  才 quad -> "YRS", 位 quad -> "NO.", 円 quad -> "YEN"; 月 and 日 quads blanked (no longer on the map).
- Month names: 19 letters A..Y appended as new block tiles (BG3 $1B0+): full-height caps in the digits' style
  (palette 0, white core = colour 3, green outline = colour 1), drawn by MonthDraw (asm/main.asm).
- Tilemap rows 18/19: 月 and 日 removed, the 位 quad moved from cols 18-19 to 15-16 (digits now at 17-19).
The block grows; blocks decompress back to back into WRAM and each uploads from its own output, and VRAM
$9B00+ is unused on story screens (docs/re/graphics.md), so the extra tiles are safe there."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import z4gfx  # noqa: E402

BLOCK = 0x09874C
HUD_FILE = 0x09872A                 # load-list target: u8 ?, u8 palette count, 32 B per palette, then BLOCK
FILE_PTR = bytes([0x2A, 0x87, 0x13])  # $13:872A as stored in the load lists
HUD_FILE_AT, HUD_FILE_END = "$5FA000", "$5FB000"  # engine bank, after the VWF code/data (asserted <= $5F9000)
QUAD = {"月": 0x81, "日": 0x83, "才": 0x85, "位": 0x87, "円": 0x89}  # BG3 tile - 0x100; bottom = +10
FIRST_LETTER_TILE = 0x1B0
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]

CAPS4 = {  # 4x7 small caps for the 16 px labels (core strokes)
    "Y": ["1..1", "1..1", ".11.", ".11.", ".11.", ".11.", ".11."],
    "R": ["111.", "1..1", "1..1", "111.", "1.1.", "1..1", "1..1"],
    "S": [".111", "1...", "1...", ".11.", "...1", "...1", "111."],
    "E": ["1111", "1...", "1...", "111.", "1...", "1...", "1111"],
    "N": ["1..1", "11.1", "11.1", "1.11", "1.11", "1..1", "1..1"],
    "O": [".11.", "1..1", "1..1", "1..1", "1..1", "1..1", ".11."],
    ".": ["0", "0", "0", "0", "0", "0", "1"],
}
CAPS3 = {  # narrower caps so "RANK" fits 16 px (N stays 4 wide: a 3-wide N reads as M)
    "R": ["11.", "1.1", "1.1", "11.", "11.", "1.1", "1.1"],
    "A": [".1.", "1.1", "1.1", "111", "1.1", "1.1", "1.1"],
    "N": ["1..1", "11.1", "11.1", "1.11", "1.11", "1..1", "1..1"],
    "K": ["1.1", "1.1", "11.", "1..", "11.", "1.1", "1.1"],
}
TOP = 6  # first row of the 7-row label caps (baseline row 12, like the kanji's bottom stroke)

BIG = {  # 5x11 caps for month names, rows 3-13 like the HUD digits; 1 px core strokes
    "A": ["..1..", ".1.1.", ".1.1.", "1...1", "1...1", "1...1", "11111", "1...1", "1...1", "1...1", "1...1"],
    "B": ["1111.", "1...1", "1...1", "1...1", "1111.", "1...1", "1...1", "1...1", "1...1", "1...1", "1111."],
    "C": [".111.", "1...1", "1....", "1....", "1....", "1....", "1....", "1....", "1....", "1...1", ".111."],
    "D": ["1111.", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1111."],
    "E": ["11111", "1....", "1....", "1....", "1111.", "1....", "1....", "1....", "1....", "1....", "11111"],
    "F": ["11111", "1....", "1....", "1....", "1111.", "1....", "1....", "1....", "1....", "1....", "1...."],
    "G": [".111.", "1...1", "1....", "1....", "1....", "1.111", "1...1", "1...1", "1...1", "1...1", ".1111"],
    "J": ["..111", "...1.", "...1.", "...1.", "...1.", "...1.", "...1.", "...1.", "1..1.", "1..1.", ".11.."],
    "L": ["1....", "1....", "1....", "1....", "1....", "1....", "1....", "1....", "1....", "1....", "11111"],
    "M": ["1...1", "11.11", "1.1.1", "1.1.1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1"],
    "N": ["1...1", "11..1", "11..1", "1.1.1", "1.1.1", "1.1.1", "1..11", "1..11", "1...1", "1...1", "1...1"],
    "O": [".111.", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", ".111."],
    "P": ["1111.", "1...1", "1...1", "1...1", "1...1", "1111.", "1....", "1....", "1....", "1....", "1...."],
    "R": ["1111.", "1...1", "1...1", "1...1", "1111.", "1.1..", "1..1.", "1..1.", "1...1", "1...1", "1...1"],
    "S": [".111.", "1...1", "1....", "1....", ".111.", "....1", "....1", "....1", "....1", "1...1", ".111."],
    "T": ["11111", "..1..", "..1..", "..1..", "..1..", "..1..", "..1..", "..1..", "..1..", "..1..", "..1.."],
    "U": ["1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", "1...1", ".111."],
    "V": ["1...1", "1...1", "1...1", "1...1", "1...1", "1...1", ".1.1.", ".1.1.", ".1.1.", "..1..", "..1.."],
    "Y": ["1...1", "1...1", "1...1", ".1.1.", ".1.1.", "..1..", "..1..", "..1..", "..1..", "..1..", "..1.."],
    "¥": ["1...1", "1...1", ".1.1.", ".1.1.", "..1..", "11111", "..1..", "11111", "..1..", "..1..", "..1.."],
}
# Shop price lists (item/parts) end in digit entry $0B = a small 円 (top $19E, bottom $1AB = block tiles
# $9E/$AB). It becomes a full-height ¥ in the digits' style; PriceYen (asm/main.asm) moves it in front.
YEN_TOP, YEN_BOTTOM = 0x9E, 0xAB
# Story item screen ($00:9D10, table 0031C7): a circled 使 ("in use") before active items, block tiles
# $A0 $A1 / $AD $AE (16x16, ring in colour 3). It becomes a circled "ON" (D13).
INUSE = (0xA0, 0xA1, 0xAD, 0xAE)


def read16(t, idx4):
    q = [[0] * 16 for _ in range(16)]
    for idx, (x0, y0) in zip(idx4, ((0, 0), (8, 0), (0, 8), (8, 8))):
        b = t[idx * 16:idx * 16 + 16]
        for r in range(8):
            for c in range(8):
                q[y0 + r][x0 + c] = ((b[2 * r] >> (7 - c)) & 1) | (((b[2 * r + 1] >> (7 - c)) & 1) << 1)
    return q


def circled(t, idx4, text, x0, top):
    """Clear everything inside the ring (between the first and last ring pixel of each row, ring rows only)
    and draw text in CAPS4, colour 3 like the ring."""
    q = read16(t, idx4)
    rows = [r for r in range(16) if any(q[r])]
    for r in rows[1:-1]:
        cols = [c for c in range(16) if q[r][c]]
        for c in range(cols[0] + 1, cols[-1]):
            q[r][c] = 0
    core = word(text, x0, top=top)
    for r in range(16):
        for c in range(16):
            if core[r][c]:
                q[r][c] = 3
    for idx, (xa, ya) in zip(idx4, ((0, 0), (8, 0), (0, 8), (8, 8))):
        t[idx * 16:idx * 16 + 16] = tile8(q, xa, ya)
LETTERS = sorted(set("".join(MONTHS)))  # 19 letters
assert set(LETTERS) <= set(BIG), set(LETTERS) - set(BIG)


def blank(w=16):
    return [[0] * w for _ in range(16)]


def word(text, x0, top=TOP, font=CAPS4, core=None):
    core, x = core or blank(), x0
    for ch in text:
        for r, bits in enumerate(font[ch]):
            for c, b in enumerate(bits):
                if b == "1":
                    core[top + r][x + c] = 1
        x += len(font[ch][0]) + 1
    assert x - 1 <= 16, f"{text} is {x - 1} px wide"
    return core


def outline(core, fill):
    w = len(core[0])
    px = [[fill if v else 0 for v in row] for row in core]
    for r in range(16):
        for c in range(w):
            if not core[r][c] and ((c > 0 and core[r][c - 1]) or (c < w - 1 and core[r][c + 1])):
                px[r][c] = 1
    return px


def tile8(px, x0, y0):
    t = bytearray(16)
    for r in range(8):
        for c in range(8):
            v = px[y0 + r][x0 + c]
            t[2 * r] |= (v & 1) << (7 - c)
            t[2 * r + 1] |= (v >> 1) << (7 - c)
    return bytes(t)


def big_letter(ch):
    core = blank(8)
    for r, bits in enumerate(BIG[ch]):
        for c, b in enumerate(bits):
            if b == "1":
                core[3 + r][1 + c] = 1  # core cols 1-5: outline fits in cols 0-6
    px = outline(core, 3)
    return tile8(px, 0, 0) + tile8(px, 0, 8)  # one block tile = BG3 top tile, then bottom tile


LABELS = {"月": blank(), "日": blank(), "才": outline(word("YRS", 1), 2),
          # user, 2026-10-28: "RANK" stacked on top of "NO." (rows 1-7 and 9-15 of the 16x16 label)
          "位": outline(word("NO.", 3, top=9, core=word("RANK", 0, top=1, font=CAPS3)), 2),
          "円": outline(word("YEN", 1), 2)}


def main():
    rom = z4gfx.ROM.read_bytes()
    tiles, _, mend = z4gfx.decompress(rom, BLOCK)
    old_len = mend - BLOCK
    t = bytearray(tiles)
    n_old = len(t) // 32
    assert n_old * 2 + 0x100 == FIRST_LETTER_TILE, "letters must follow the last HUD tile"
    # labels
    for k, px in LABELS.items():
        q = QUAD[k]
        for idx, (x0, y0) in zip((q, q + 1, q + 10, q + 11), ((0, 0), (8, 0), (0, 8), (8, 8))):
            t[idx * 16:idx * 16 + 16] = tile8(px, x0, y0)
    yen = big_letter("¥")
    t[YEN_TOP * 16:YEN_TOP * 16 + 16], t[YEN_BOTTOM * 16:YEN_BOTTOM * 16 + 16] = yen[:16], yen[16:]
    circled(t, INUSE, "ON", 2, 5)
    # tilemap rows 18 (top) / 19 (bottom)
    def put(row, col, word16):
        o = 2 * (row * 32 + col)
        t[o:o + 2] = word16.to_bytes(2, "little")
    for col in (3, 4, 7, 8, 18, 19):
        put(18, col, 0x0180)
        put(19, col, 0x0180)
    q = 0x100 + QUAD["位"]
    put(18, 15, 0x2500 | q), put(18, 16, 0x2500 | (q + 1)), put(19, 15, 0x2500 | (q + 10)), put(19, 16, 0x2500 | (q + 11))
    # month letters
    for ch in LETTERS:
        t += big_letter(ch)
    new = z4gfx.compress(bytes(t), rom[BLOCK:BLOCK + 2])
    assert z4gfx.decompress(new)[0] == bytes(t)
    cpu = lambda off: ((off >> 15) << 16) | 0x8000 | (off & 0x7FFF)
    lines = [f"; generated by tools/hudfont.py - HUD block: {old_len} -> {len(new)} bytes, {n_old} -> {len(t) // 32} tiles"]
    if len(new) <= old_len:
        lines.append(f"org ${cpu(BLOCK):06X}")
        data = new
    else:  # relocate the whole file: [2-byte header][palettes][block]; load lists point at the file start
        refs = [i for i in range(len(rom) - 5) if rom[i:i + 5] == bytes([0x00, 0x48]) + FILE_PTR]
        assert refs, "HUD load-list entries not found"
        lines.append(f"org {HUD_FILE_AT}")
        lines.append("HudFile:")
        data = rom[HUD_FILE:BLOCK] + new
    for i in range(0, len(data), 32):
        lines.append("db " + ",".join(f"${b:02X}" for b in data[i:i + 32]))
    if len(new) > old_len:
        lines.append(f"assert pc() <= {HUD_FILE_END}")
        for r in refs:  # load-list entries: u16 VRAM word address, then the 24-bit file pointer
            lines.append(f"org ${cpu(r + 2):06X} : dl HudFile  ; load list entry at file {r:06X}")
    (ROOT / "asm" / "gen" / "hud.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    m = ["; generated by tools/hudfont.py - per month: 3 letters as top-tile low bytes (bottom tile = top + 1)",
         "MonthTiles:"]
    for name in MONTHS:
        m.append("db " + ",".join(f"${(FIRST_LETTER_TILE + 2 * LETTERS.index(c)) & 0xFF:02X}" for c in name)
                 + f"  ; {name}")
    (ROOT / "asm" / "gen" / "hud_months.asm").write_text("\n".join(m) + "\n", encoding="utf-8")
    print(f"HUD block {old_len} -> {len(new)} bytes ({'in place' if len(new) <= old_len else 'RELOCATE'}); "
          f"{len(LETTERS)} letters at ${FIRST_LETTER_TILE:03X}-${FIRST_LETTER_TILE + 2 * len(LETTERS) - 1:03X}")


if __name__ == "__main__":
    main()
