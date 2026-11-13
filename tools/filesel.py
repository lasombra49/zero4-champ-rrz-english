"""File select screen in English (graphics survey G1): the words are 16x16 sprites from LZ block #86 ($C2:5F40,
4bpp, to VRAM $6000), placed by OAM record lists at $C8:0174-$C8:0303 (x, y, tile, attr).

    python3 -X utf8 tools/filesel.py [--png OUT]   -> build/gfx86.bin (LZ) + asm/gen/filesel.asm (run by build.py)

Sheet coordinates (tile t at x = (t % 16) * 8, y = (t // 16) * 8), ink colour 1 with shadow 2 at (+1, 0) and
(+1, +1) as the original glyphs:
  ファイル (tiles $0A-$0D, x 80-111, y 0-15)  -> FILE, one letter per 8 px cell (the erase prompt shows this strip
      shifted by 8 px through tiles $0B/$0D, so the prompt reads "F" (box) + "ILE")
  空 ($0E) + き ($2E)                         -> EMPTY over the unused 秒 tile ($26) + き; the records move き from
      x 136 to x 112 next to it and point 空 to $26 ($0E is cleared: the prompt's $0D sprite overlaps it)
  時間 ($20/$22) -> HRS, 分 ($24) -> MIN (play time "123 HRS 45 MIN"), 最初から ($28-$2C) -> NEW GAME
  erase prompt box ($80-$AF): "ファイル1を消しますか?  はい  いいえ" -> "FILE 1: ERASE?  YES  NO" (YES keeps ink 4,
      NO ink 5: the cursor highlights them by palette)
The file digits move 4 px right (FILE 1). The new block goes to $FE:0000 and table entry 86 ($C5:0204) points there.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402

SRC, ENTRY, DEST = 0xC25F40, 0xC50204, 0xFE0000
FONT = 0x0FEF10
CODE = {c: 0x68 + i for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}
CODE.update({"?": 0x84, ":": None, " ": None, "1": 0x5F})


class Sheet:
    def __init__(self, data):
        self.d = bytearray(data)

    def get(self, x, y):
        off, r, s = 32 * ((y // 8) * 16 + x // 8), y % 8, 7 - x % 8
        d = self.d
        return (((d[off + 2 * r] >> s) & 1) | (((d[off + 2 * r + 1] >> s) & 1) << 1)
                | (((d[off + 16 + 2 * r] >> s) & 1) << 2) | (((d[off + 17 + 2 * r] >> s) & 1) << 3))

    def set(self, x, y, v):
        off, r, s = 32 * ((y // 8) * 16 + x // 8), y % 8, 7 - x % 8
        for k, o in enumerate((2 * r, 2 * r + 1, 16 + 2 * r, 17 + 2 * r)):
            self.d[off + o] = (self.d[off + o] & ~(1 << s)) | (((v >> k) & 1) << s)

    def clear(self, x0, y0, x1, y1, keep=None):
        for y in range(y0, y1):
            for x in range(x0, x1):
                if keep is None or self.get(x, y) != keep:
                    self.set(x, y, 0)


# compact caps (11 rows, about 5 px wide): the game's 8x16 serif capitals are 6-7 px and do not fit the 16 px
# sprites (EMPTY, YES, MIN, NEW GAME)
C11 = {
    "A": [".###.", "#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["####", "#...", "#...", "#...", "###.", "#...", "#...", "#...", "#...", "#...", "####"],
    "F": ["####", "#...", "#...", "#...", "###.", "#...", "#...", "#...", "#...", "#...", "#..."],
    "G": [".###.", "#...#", "#....", "#....", "#....", "#.###", "#...#", "#...#", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#"],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "L": ["#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#.#.#", "#.#.#", "#..##", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "#...#", "####.", "#....", "#....", "#....", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "#...#", "####.", "#.#..", "#..#.", "#..#.", "#...#", "#...#", "#...#"],
    "S": [".###", "#...", "#...", "#...", ".##.", "...#", "...#", "...#", "...#", "...#", "###."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "?": [".##.", "#..#", "...#", "...#", "..#.", ".#..", ".#..", ".#..", "....", ".#..", ".#.."],
    ":": ["..", "..", "..", "##", "##", "..", "..", "..", "##", "##", ".."],
}


def glyph(rom, ch):
    """Rows (16) of a compact cap as sets of x, ink on rows 2-12."""
    if ch == " ":
        return [set() for _ in range(16)]
    rows = C11[ch]
    return [set() for _ in range(2)] + [{c for c, p in enumerate(r) if p == "#"} for r in rows] + \
        [set() for _ in range(3)]


def width(rows, ch):
    xs = set().union(*rows)
    return 3 if ch == " " else (max(xs) - min(xs) + 1 if xs else 0)


def render(rom, text, w, prop=True, cell=8, gap=1, tight=False):
    """Text -> 16-row bitmap of w px (ink positions), centred; prop: advance = ink width + gap."""
    pieces = []
    for ch in text:
        rows = glyph(rom, ch)
        xs = set().union(*rows)
        lo = min(xs) if xs else 0
        pieces.append(([{x - lo for x in r} for r in rows], width(rows, ch) if prop else cell))
    total = sum(a for _, a in pieces) + (gap * (len(pieces) - 1) if prop else 0)
    if total > w:
        if tight and total - (len(pieces) - 1) * gap <= w:
            gap, total = 0, total - (len(pieces) - 1) * gap
        else:
            sys.exit(f"filesel: {text!r} is {total} px, room {w}")
    pen, out = (w - total) // 2, [set() for _ in range(16)]
    for rows, adv in pieces:
        off = pen if prop else pen + (cell - max(1, len(set().union(*rows)) and max(set().union(*rows)) + 1)) // 2
        for r in range(16):
            out[r] |= {off + x for x in rows[r]}
        pen += adv + (gap if prop else 0)
    return out


def blit(sh, bm, x0, y0, ink=1, shadow=2, dy=0):
    for r in range(16):
        for x in bm[r]:
            if 0 <= r + dy < 16:
                sh.set(x0 + x, y0 + r + dy, ink)
    for r in range(16):
        for x in bm[r]:
            for sx, sy in ((1, 0), (1, 1)):
                X, Y = x0 + x + sx, y0 + r + dy + sy
                if Y < y0 + 16 and sh.get(X, Y) == 0:
                    sh.set(X, Y, shadow)


def main():
    rom = lz.ROM.read_bytes()
    data, _ = lz.decompress(rom, lz.file_off(SRC))
    sh = Sheet(data)
    # FILE: one letter per 8 px cell (x 80-111)
    sh.clear(80, 0, 128, 16)
    for i, ch in enumerate("FILE"):
        blit(sh, render(rom, ch, 8), 80 + 8 * i, 0)
    # EMPTY over $26 (x 48-63) + き $2E (x 112-127), row y 16-31
    sh.clear(48, 16, 64, 32); sh.clear(112, 16, 128, 32)
    bm = render(rom, "EMPTY", 32)
    blit(sh, [{x for x in r if x < 16} for r in bm], 48, 16)
    blit(sh, [{x - 16 for x in r if x >= 16} for r in bm], 112, 16)
    # HRS (x 0-31), MIN (x 32-47), NEW GAME (x 64-111)
    sh.clear(0, 16, 48, 32); sh.clear(64, 16, 112, 32)
    # tiles $23/$33 (x 24-31) are the blank digit of the play time: HRS and its shadow stay left of x 24
    blit(sh, render(rom, "HRS", 24), 0, 16)
    blit(sh, render(rom, "MIN", 16, tight=True), 32, 16)   # its sprite moves 2 px right (records below)
    blit(sh, render(rom, "NEW GAME", 48, tight=True), 64, 16)
    # erase prompt: sheet x 5-15 -> screen 29-39 ("F"), x 16-79 -> screen 80-143, YES x 80-95, NO x 96-127
    sh.clear(5, 70, 128, 89, keep=3)              # the box frame (colour 3) stays
    blit(sh, render(rom, "F", 8), 8, 71)
    blit(sh, render(rom, ": ERASE?", 64), 16, 71)
    blit(sh, render(rom, "YES", 16, tight=True), 80, 71, ink=4)
    blit(sh, render(rom, "NO", 32), 96, 71, ink=5)
    (ROOT / "build").mkdir(exist_ok=True)
    packed = lz.compress(bytes(sh.d))
    back, _ = lz.decompress(packed + b"\0" * 16, 0)
    assert back == bytes(sh.d), "lz roundtrip"
    (ROOT / "build" / "gfx86.bin").write_bytes(packed)
    recs = 0xC80000
    lines = ["; generated by tools/filesel.py: file select sprites in English (block #86 -> $FE:0000)", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfx86.bin\"",
             f"org ${ENTRY:06X} : dl ${DEST:06X}    ; LZ table entry 86"]
    for row in (0x01A4, 0x01EC, 0x0234):          # 空 record -> tile $26; き record x 136 -> 112
        lines.append(f"org ${recs + row + 2:06X} : db $26")
        lines.append(f"org ${recs + row + 4:06X} : db $70")
    for row in (0x01A4, 0x01EC, 0x0234):          # play-time digit records: blank tile $3F (now EMPTY's Y
        for k in range(10):                        # stem) -> $4F, blank in both sheets
            lines.append(f"org ${recs + row + 0x20 + 4 * k + 2:06X} : db $4F")
        lines.append(f"org ${recs + row + 0x10:06X} : db $DB")   # MIN sprite x 217 -> 219: a gap after the digits
    for a in (0x018C, 0x0190, 0x0194, 0x0198, 0x019C, 0x01A0):   # file digits x 56 -> 60
        lines.append(f"org ${recs + a:06X} : db $3C")
    for a in (0x02FC, 0x0300):                     # erase prompt digit x 64 -> 68
        lines.append(f"org ${recs + a:06X} : db $44")
    (ROOT / "asm" / "gen" / "filesel.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"filesel: block #86 {len(packed)} bytes LZ at ${DEST:06X}")
    if "--png" in sys.argv:
        from PIL import Image
        im = Image.new("RGB", (128, 128))
        cols = {0: (0, 0, 40), 1: (0, 224, 224), 2: (0, 90, 90), 3: (0, 160, 160), 4: (200, 200, 0),
                5: (200, 100, 0), 6: (90, 90, 90)}
        for y in range(128):
            for x in range(128):
                im.putpixel((x, y), cols.get(sh.get(x, y), (255, 0, 255)))
        im.resize((512, 512), Image.NEAREST).save(sys.argv[sys.argv.index("--png") + 1])


if __name__ == "__main__":
    main()
