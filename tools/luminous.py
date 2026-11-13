"""Luminous Road pachinko machine: the LCD's scrolling texts in English.

    python3 -X utf8 tools/luminous.py   -> build/gfxluminous.bin + asm/gen/luminous.asm (run by build.py)

The machine's LCD shows three scrolling texts (the Luminous kingdom prologue, the staff roll, the hero's defeat)
as 8 x 8 sprites from font #30 ($C6:755E, LZ, 160 4bpp tiles to OBJ VRAM $6600 = tiles $60-$FF: digits, kana,
a few kanji, frame pieces). The texts are records in bank $C2: y (scroll position), count, x, then count tile
codes; $FF ends a text. Starts $C2:B6EF / $B76C / $B7C2, loaded by LDA #imm at $C2:B3BF / $AE5D / $B239 (the
bank is fixed, and bank $C2 has no free space: the English must fit the 253 bytes of the originals).
English: capitals drawn (5 x 7, colour F like the kana) over kana slots from $6A on, lines of up to 9 letters
centred on x = $80 as the originals.
The new font goes to $FD:E000 and table entry 30 points there.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
TABLE = 0x050000
IDX = 30
DEST, DEST_END = 0xFDE000, 0xFE0000
TEXT, TEXT_END = 0x02B6EF, 0x02B7EC
REFS = (0x02B3BF, 0x02AE5D, 0x02B239)
FIRST_SLOT = 0x6A
SPACE = 0xB0                           # an empty glyph of the font
# (y, text): one text per list, in the order of REFS
STORIES = [
    [(0x00, "LUMINOUS"), (0x0C, "WAS THE"), (0x18, "LAND OF"), (0x24, "LIGHT."), (0x40, "BUT DEMON"),
     (0x4C, "GOMA ROSE"), (0x58, "TO BRING"), (0x64, "RUIN AND"), (0x70, "A WINTER"), (0x7C, "OF FEAR.")],
    [(0x04, "PLANNING"), (0x12, "KAMINAGA"), (0x24, "MUSIC"), (0x32, "SUEMURA"), (0x44, "ASSISTANT"),
     (0x52, "FUJII"), (0x64, "MADE BY"), (0x72, "MEDIA"), (0x7E, "RINGS"), (0x9C, "FIN")],
    [(0x10, "SEEK HAS"), (0x1C, "LOST."), (0x28, "BUT HE"), (0x34, "WON'T"), (0x40, "GIVE UP!")],
]
F5 = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    ".": [".....", ".....", ".....", ".....", ".....", ".....", "..#.."],
    ",": [".....", ".....", ".....", ".....", ".....", "..#..", ".#..."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
}


def entry(rom, idx):
    o = TABLE + 6 * idx
    return (rom[o + 2] & 0x3F) << 16 | rom[o + 1] << 8 | rom[o]


def put(d, t, x, y, v):
    for p in range(4):
        i = t * 32 + (p // 2) * 16 + 2 * y + (p & 1)
        d[i] = (d[i] & ~(1 << (7 - x)) & 0xFF) | (((v >> p) & 1) << (7 - x))


def build(rom):
    font = bytearray(lz.decompress(rom, entry(rom, IDX))[0])
    used = sorted({c for story in STORIES for _, s in story for c in s if c != " "})
    assert not any(font[(SPACE - 0x60) * 32:(SPACE - 0x5F) * 32]), "space slot not blank"
    code = {" ": SPACE}
    for k, ch in enumerate(used):
        slot = FIRST_SLOT + k
        assert slot < 0xD0, "out of kana slots"
        t = slot - 0x60
        code[ch] = slot
        for y in range(8):
            for x in range(8):
                put(font, t, x, y, 0)
        for r, row in enumerate(F5[ch]):
            for c, v in enumerate(row):
                if v == "#":
                    put(font, t, 1 + c, r, 0xF)
    blob, starts = bytearray(), []
    for story in STORIES:
        starts.append(TEXT + len(blob))
        for y, s in story:
            assert len(s) <= 9, s
            blob += bytes([y, len(s), 0x80 - 4 * len(s)]) + bytes(code[c] for c in s)
        blob.append(0xFF)
    assert TEXT + len(blob) <= TEXT_END, f"luminous texts: {len(blob)} bytes, room for {TEXT_END - TEXT}"
    blob += b"\xFF" * (TEXT_END - TEXT - len(blob))
    return bytes(font), bytes(blob), starts


def main():
    rom = ROM.read_bytes()
    font, text, starts = build(rom)
    packed = lz.compress(font)
    assert lz.decompress(packed + b"\0" * 8, 0)[0] == font
    assert DEST + len(packed) <= DEST_END
    lines = ["; generated by tools/luminous.py: Luminous Road LCD texts (font sys1 #30, texts $C2:B6EF)", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfxluminous.bin\"",
             f"org ${0xC00000 | TABLE + 6 * IDX:06X} : db ${DEST & 0xFF:02X},${DEST >> 8 & 0xFF:02X},${DEST >> 16:02X}",
             f"org ${0xC00000 | TEXT:06X}"]
    for k in range(0, len(text), 16):
        lines.append("db " + ",".join(f"${b:02X}" for b in text[k:k + 16]))
    for at, s in zip(REFS, starts):
        lines.append(f"org ${0xC00000 | at:06X} : dw ${s & 0xFFFF:04X}")
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "gfxluminous.bin").write_bytes(packed)
    (ROOT / "asm" / "gen" / "luminous.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"luminous: texts {sum(1 for b in text if b != 0xFF)} bytes, font {len(packed)} bytes at ${DEST:06X}")


if __name__ == "__main__":
    main()
