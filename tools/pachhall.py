"""Pachinko card (Minigames mode): the hall's machine list and its lines, in English.

    python3 -X utf8 tools/pachhall.py [--sheet OUT.png]   -> build/gfxpachhall*.bin + asm/gen/pachhall.asm

After the card's title the player picks a machine in a hall (sys1 #58 tiles, VRAM $0000; #59 BG1 map, tile
codec, VRAM $5400, 14 rows) with a girl in the dialogue box. Two things say Japanese there:
  Machine list  map #59 rows 1-2 / 4-5 / 7-8, cols 22-28 (one palette per line, 4 / 5 / 6, swapped to light
                the cursor line): Wチャンス!! / ルミナスロード / パーフェクト7 -> W Chance!! / Luminous /
                Perfect 7 (as the story's parlor rules menu), ink 1 on 0, the dialogue font's English glyphs (tools/mkfont.py, read from the
                built ROM) with VWF advances; new tiles appended to #58 ($D7 on), #59 entries repointed.
  Lines         five strings at $C2:E978-$EA27 printed by $C2:E768 (words: $FFFF end, $FFFE new line, bit 15
                = a 12 x 12 glyph of the font at $E6:1310, else a glyph of the 1-byte font at $CF:EF10);
                $C2:DAB9 picks one of the first three by mode, $C2:DF27 the fifth, and $C2:DF34 copies the
                fourth to $7F:2000 and writes the machine number into its first three words (1-byte digit
                glyphs). English: each line is set with the same dialogue glyphs (capitals rows 1-12) and cut
                into 12 x 12 cells; the cells go after a copy of the first 256 glyphs of the $E6 font in a new
                font at $FB:C000 (the fourteen font reads of the printer at $C2:E89A-$E969 point there) and
                the strings move to $FB:A000 (each picker's LDA / LDX #$0082 or MVN bank patched).
  Win scene     the LIMIT TRIAL result ($C2:DE89, string 4) shows two brush glyphs from sys1 #62 -> BIG / WIN
                (see cheer()).
"""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx2  # noqa: E402
import lz  # noqa: E402
from tbl import Table  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
BUILT = ROOT / "build" / "zero4rrz_en.sfc"
TABLE = 0x050000
TILES, MAP, CHEER = 58, 59, 62
CHEER_DEST = 0xFB5000
OLD_FONT, NEW_FONT, COPY = 0x261310, 0xFBC000, 256
STR_DEST, TILE_DEST, DEST_END = 0xFBA000, 0xFB2000, 0xFB8000
LIST = [(1, "W Chance!!"), (4, "Luminous"), (7, "Perfect 7")]   # (map row of the line's top, text); the
                                                                    # panel's frame covers x 240 on
LIST_COLS = (22, 30)
LINES = [["WHICH MACHINE", "WILL YOU PLAY?"],                # $C2:E978 (Minigames mode)
         ["WHICH MACHINE", "SHOULD I PLAY?"],                 # $C2:E98E
         ["WHICH ONE SHOULD", "I CLEAN OUT?"],                # $C2:E9A2
         ["###: PAYOUT LIMIT", "REACHED. THANK YOU!"],         # $C2:E9BA: ### = the machine number (JP: 100番台の
                                                               # お客様・・・ a PA call to machine 100's player)
         ["I BURNED... BURNED OUT...", "TO PURE WHITE ASH..."]]   # $C2:E9F4 (Ashita no Joe)
MAXW = 168


def glyphs():
    import mkfont
    font = mkfont.english_glyphs()
    return lambda ch: font[ch]


def strip(text, g, rows=range(16)):
    """Pixel rows of text (1 = ink) in VWF spacing."""
    w = sum(g(c)[1] for c in text)
    px = [[0] * w for _ in rows]
    x = 0
    for c in text:
        bits, a = g(c)
        for i, y in enumerate(rows):
            for k in range(8):
                if bits[y] >> (7 - k) & 1 and x + k < w:
                    px[i][x + k] = 1
        x += a
    return px


def pack12(cell):
    bits = 0
    for y in range(12):
        for x in range(12):
            bits = bits << 1 | cell[y][x]
    return bits.to_bytes(18, "big")


def lines(rom, g):
    font = bytearray(rom[OLD_FONT:OLD_FONT + 18 * COPY])
    made, blobs = {}, []
    for k, text in enumerate(LINES):
        words = []
        for n, line in enumerate(text):
            if n:
                words.append(0xFFFE)
            if line.startswith("###"):
                words += [0x58, 0x58, 0x58]             # placeholders: $C2:DF45 writes the digits
                line = line[3:]
            px = strip(line, g, range(1, 13))
            w = len(px[0])
            assert w <= MAXW, (line, w)
            for c in range((w + 11) // 12):
                cell = [[px[y][12 * c + x] if 12 * c + x < w else 0 for x in range(12)] for y in range(12)]
                b = pack12(cell)
                if b not in made:
                    made[b] = COPY + len(made)
                    font += b
                words.append(0x8000 | made[b])
        words.append(0xFFFF)
        blobs.append(struct.pack(f"<{len(words)}H", *words))
    return bytes(font), blobs


def panel(rom, g):
    st, ft, vt = entry(rom, TILES)
    sm, fm, vm = entry(rom, MAP)
    tiles = bytearray(gfx2.sys1_decode(rom, st, ft, vt)[1])
    words = list(struct.unpack("<448H", gfx2.sys1_decode(rom, sm, fm, vm)[1]))
    made = {}
    c0, c1 = LIST_COLS
    for r0, text in LIST:
        px = strip(text, g)
        w = len(px[0])
        assert w <= 8 * (c1 - c0), (text, w)
        for r in (r0, r0 + 1):
            for c in range(c0, c1):
                cell = [[px[8 * (r - r0) + y][8 * (c - c0) + x] if 8 * (c - c0) + x < w else 0 for x in range(8)]
                        for y in range(8)]
                b = bytearray(32)
                for y in range(8):
                    for x in range(8):
                        if cell[y][x]:
                            b[2 * y] |= 1 << (7 - x)        # colour 1 = plane 0
                b = bytes(b)
                if b not in made:
                    made[b] = len(tiles) // 32
                    tiles += b
                words[r * 32 + c] = (words[r * 32 + c] & 0xFC00) | made[b]
    assert len(tiles) // 32 <= 0x200
    return bytes(tiles), struct.pack("<448H", *words)


def cheer(rom):
    """sys1 #62 (sprites, tile codec, VRAM $6000): the two brush glyphs over the LIMIT TRIAL win scene (tiles
    $00-$07 / $20-$27, OAM table $C2:EC96: 32x32 at x 72 and x 152) -> BIG / WIN in the same colours (fill F,
    ring 3, outer ring 9)."""
    import luminous
    st, ft, vt = entry(rom, CHEER)
    d = bytearray(gfx2.sys1_decode(rom, st, ft, vt)[1])
    for k, word in enumerate(("BIG", "WIN")):
        core = set()
        for n, ch in enumerate(word):
            for r in range(20):
                for c in range(7):
                    if luminous.F5[ch][r * 7 // 20][c * 5 // 7] == "#":
                        core |= {(2 + 10 * n + c, 6 + r), (3 + 10 * n + c, 6 + r)}
        r1 = {(x + dx, y + dy) for x, y in core for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - core
        r2 = {(x + dx, y + dy) for x, y in core | r1 for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - core - r1
        for y in range(32):
            for x in range(32):
                v = 0xF if (x, y) in core else 3 if (x, y) in r1 else 9 if (x, y) in r2 else 0
                t = 4 * k + (y // 8) * 16 + x // 8
                for p in range(4):
                    i = t * 32 + (p // 2) * 16 + 2 * (y % 8) + (p & 1)
                    d[i] = (d[i] & ~(1 << (7 - x % 8)) & 0xFF) | (((v >> p) & 1) << (7 - x % 8))
    return bytes(d)


def entry(rom, idx):
    o = TABLE + 6 * idx
    return 0xC00000 | (rom[o + 2] & 0x3F) << 16 | rom[o + 1] << 8 | rom[o], rom[o + 5], rom[o + 4]


def main():
    rom = ROM.read_bytes()
    g = glyphs()
    font, blobs = lines(rom, g)
    tiles, mp = panel(rom, g)
    pt = lz.compress(tiles)
    assert lz.decompress(pt + b"\0" * 8, 0)[0] == tiles
    pm = gfx2.tile_encode(mp, rom[entry(rom, MAP)[0] & 0x3FFFFF])
    assert gfx2.tile_decode(pm, 0)[0] == mp
    assert TILE_DEST + len(pt) + len(pm) <= DEST_END and NEW_FONT + len(font) <= 0xFC0000
    addrs, sblob = [], b""
    for b in blobs:
        addrs.append(STR_DEST + len(sblob))
        sblob += b
    assert STR_DEST + len(sblob) <= NEW_FONT
    out = ROOT / "build"
    (out / "gfxpachhall_font.bin").write_bytes(font)
    (out / "gfxpachhall_str.bin").write_bytes(sblob)
    (out / "gfxpachhall_bg.bin").write_bytes(pt + pm)
    lo = lambda a: f"${a & 0xFFFF:04X}"
    lines_ = ["; generated by tools/pachhall.py: pachinko hall (Minigames mode) in English", "hirom",
              f"org ${NEW_FONT:06X} : incbin \"../../build/gfxpachhall_font.bin\"",
              f"org ${STR_DEST:06X} : incbin \"../../build/gfxpachhall_str.bin\"",
              f"org ${TILE_DEST:06X} : incbin \"../../build/gfxpachhall_bg.bin\""]
    ch = cheer(rom)
    pc = gfx2.tile_encode(ch, rom[entry(rom, CHEER)[0] & 0x3FFFFF])
    assert gfx2.tile_decode(pc, 0)[0] == ch and TILE_DEST + len(pt) + len(pm) <= CHEER_DEST
    assert CHEER_DEST + len(pc) <= DEST_END
    (out / "gfxpachhall_cheer.bin").write_bytes(pc)
    lines_.append(f"org ${CHEER_DEST:06X} : incbin \"../../build/gfxpachhall_cheer.bin\"")
    for idx, a in ((TILES, TILE_DEST), (MAP, TILE_DEST + len(pt)), (CHEER, CHEER_DEST)):
        lines_.append(f"org ${0xC00000 | TABLE + 6 * idx:06X} : db ${a & 0xFF:02X},${a >> 8 & 0xFF:02X},${a >> 16:02X}")
    for at in range(0x02E89A, 0x02E970):                     # the printer's 12 x 12 font reads
        if rom[at] == 0xBF and rom[at + 2:at + 4] == b"\x13\xE6" and rom[at + 1] in (0x10, 0x11, 0x12):
            lines_.append(f"org ${0xC00000 | at + 1:06X} : dl ${NEW_FONT + rom[at + 1] - 0x10:06X}")
    pick = [(0x02DABA, addrs[1]), (0x02DAC2, addrs[0]), (0x02DACA, addrs[2]), (0x02E21E, addrs[0]),
            (0x02DF28, addrs[4]), (0x02DF35, addrs[3])]
    for at, a in pick:
        assert rom[at - 1] in (0xA9, 0xA2)
        lines_.append(f"org ${0xC00000 | at:06X} : dw {lo(a)}")
    for at in (0x02DACD, 0x02E221, 0x02DF2B):                 # LDX #$0082 -> the strings' bank
        assert rom[at - 1:at + 2] == b"\xA2\x82\x00"
        lines_.append(f"org ${0xC00000 | at:06X} : dw ${STR_DEST >> 16:04X}")
    n4 = len(blobs[3])
    assert rom[0x02DF3A:0x02DF3D] == b"\xA9\x3F\x00" and rom[0x02DF3E:0x02DF41] == b"\x54\x7F\x82"
    lines_ += [f"org $C2DF3B : dw ${n4 - 1:04X}", f"org $C2DF40 : db ${STR_DEST >> 16:02X}"]
    (ROOT / "asm" / "gen" / "pachhall.asm").write_text("\n".join(lines_) + "\n", encoding="utf-8")
    print(f"pachhall: font {len(font)} bytes, strings {len(sblob)}, hall bg {len(pt) + len(pm)}")


if __name__ == "__main__":
    main()
