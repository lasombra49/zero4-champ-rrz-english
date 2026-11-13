"""Japanese lettering painted into story scene pictures, redone in English.

    python3 -X utf8 tools/scenepics.py [--png DIR]   -> build/gfxpics.bin + asm/gen/scenepics.asm (run by build.py)

Scene pictures are system-2 triples: 8bpp tiles (LZSS, to $7E:8000), palette (to CGRAM $20), tilemap (to $7E:F000,
32 x 32 entries). An edit works on the picture's pixels (colour indices) and writes back only tiles that one map
cell uses (asserted), so the block keeps its size.
- Opening montage, the hero's vandalised car (entries 1383 / 1385): the door's バカ ("idiot") and the window's
  のろま ("slowpoke") become IDIOT and SLOW, in the strokes' own colours.
New blocks go to $FC:0000 (banks $FC-$FD are free of text; docs/status.md) and the entries point there.
"""
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx2  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
GTABLE = 0x140000
DEST, DEST_END = 0xFC0000, 0xFE0000
F = {"I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"], "D": ["##.", "#.#", "#.#", "#.#", "#.#", "#.#", "##."],
     "O": [".#.", "#.#", "#.#", "#.#", "#.#", "#.#", ".#."], "T": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#."],
     "S": [".##", "#..", "#..", ".#.", "..#", "..#", "##."], "L": ["#..", "#..", "#..", "#..", "#..", "#..", "###"],
     "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
     "F": ["###", "#..", "#..", "##.", "#..", "#..", "#.."], "U": ["#.#", "#.#", "#.#", "#.#", "#.#", "#.#", ".#."],
     "J": ["..#", "..#", "..#", "..#", "..#", "#.#", ".#."], "H": ["#.#", "#.#", "#.#", "###", "#.#", "#.#", "#.#"],
     "A": [".#.", "#.#", "#.#", "###", "#.#", "#.#", "#.#"], "R": ["##.", "#.#", "#.#", "##.", "#.#", "#.#", "#.#"],
     "E": ["###", "#..", "#..", "##.", "#..", "#..", "###"]}


class Pic:
    def __init__(self, rom, tiles_idx, map_idx):
        self.rom, self.ti, self.mi = rom, tiles_idx, map_idx
        self.tsrc = self.src(tiles_idx)
        self.t = bytearray(gfx2.lzss_decode(rom, self.tsrc & 0x3FFFFF)[0])
        m = gfx2.lzss_decode(rom, self.src(map_idx) & 0x3FFFFF)[0]
        self.map = [struct.unpack_from("<H", m, 2 * i)[0] for i in range(len(m) // 2)]
        self.uses = Counter(e & 0x3FF for e in self.map)
        self.px, self.cell = {}, {}
        for i, e in enumerate(self.map):
            c, r = i % 32, i // 32
            t = e & 0x3FF
            for y in range(8):
                for x in range(8):
                    xx, yy = (7 - x if e & 0x4000 else x), (7 - y if e & 0x8000 else y)
                    self.px[(c * 8 + x, r * 8 + y)] = self.get(t, xx, yy)
        self.dirty = set()

    def src(self, idx):
        return struct.unpack_from("<I", self.rom, GTABLE + 6 * idx)[0] & 0xFFFFFF

    def get(self, t, x, y):
        o = t * 64
        return sum(((self.t[o + (p // 2) * 16 + 2 * y + (p & 1)] >> (7 - x)) & 1) << p for p in range(8))

    def set(self, x, y, v):
        self.px[(x, y)] = v
        self.dirty.add((x // 8, y // 8))

    def clean(self, x0, x1, y0, y1, bad):
        """Repaint the pixels bad() picks with the commonest good colour on their row (+-6 px)."""
        for y in range(y0, y1):
            for x in range(x0, x1):
                if bad(self.px[(x, y)]):
                    near = [self.px[(xx, y)] for xx in range(x - 6, x + 7) if not bad(self.px.get((xx, y), 0))]
                    if near:
                        self.set(x, y, Counter(near).most_common(1)[0][0])

    def text(self, s, x, y, colour, wide=1):
        for ch in s:
            g = F[ch]
            for r, row in enumerate(g):
                for k, v in enumerate(row):
                    if v == "#":
                        for a in range(wide):
                            self.set(x + k * wide + a, y + r, colour)
            x += (len(g[0]) + 1) * wide

    def tiles(self):
        for i, e in enumerate(self.map):
            c, r = i % 32, i // 32
            if (c, r) not in self.dirty:
                continue
            t = e & 0x3FF
            others = [(j % 32, j // 32) for j, f in enumerate(self.map) if f & 0x3FF == t and j != i]
            if getattr(self, "fresh", False) and (e & 0xC000 or others):
                # a new tile appended after the block's last one (the decoder writes it past the old end of
                # $7E:8000+); this cell alone points to it, unflipped
                t = len(self.t) // 64
                self.t += bytes(64)
                self.map[i] = (e & 0x3C00) | t
                self.map_changed = True
            else:
                assert not e & 0xC000 and all(rr == 0 for cc, rr in others), \
                    f"tile {t:#x} at {c},{r} is flipped or shared with a visible cell {others}"   # row 0: under the frame
            o = t * 64
            self.t[o:o + 64] = bytes(64)
            for y in range(8):
                for x in range(8):
                    v = self.px[(c * 8 + x, r * 8 + y)]
                    for p in range(8):
                        self.t[o + (p // 2) * 16 + 2 * y + (p & 1)] |= ((v >> p) & 1) << (7 - x)
        return bytes(self.t)


def graffiti(rom):
    p = Pic(rom, 1383, 1385)
    p.clean(58, 104, 80, 93, lambda v: 49 <= v <= 55)        # door strokes (dark) on the light body
    p.text("IDIOT", 60, 82, 53, wide=2)
    p.clean(80, 101, 67, 75, lambda v: v >= 54)               # window strokes (light) on the dark glass
    p.text("SLOW", 82, 68, 58)
    return p


def fujiharu(rom):
    """Fujiharu & Co.'s shop front (entries 568 / 570): the blue sign's 藤春 / 商会 either side of its red
    logo become FUJI / HARU in the kanji's light colour on the sign's blue."""
    p = Pic(rom, 568, 570)
    blue = {97, 106, 100}
    for x0, x1 in ((40, 63), (78, 100)):
        for y in range(27, 36):
            for x in range(x0, x1):
                if p.px[(x, y)] not in blue:
                    p.set(x, y, 97 if (x + y) % 2 else 106)
    p.text("FUJI", 44, 28, 94)
    p.text("HARU", 82, 28, 94)
    return p


def automax(rom):
    """Automax parts store interior (entries 547 / 549): the blue katakana on the striped banner (コーナー) becomes
    SALE, and the sale sign's オフ after its red 40 becomes OFF (the tiny price cards stay as drawn clutter)."""
    p = Pic(rom, 547, 549)
    p.fresh = True                       # the banner's tiles repeat (flipped) in row 1, which shows: new tiles
    p.clean(30, 49, 21, 30, lambda v: v in (0x64, 0x67, 0x6A, 0x6E))
    p.text("SALE", 32, 22, 0x6E)
    sign = (0x4C, 0x69, 0x71, 0x64, 0x65, 0x6E, 0x30, 0x7B, 0x7C, 0x7D, 0x7F, 0x2A, 0x35, 0x42, 0x4D, 0x24)
    p.clean(101, 113, 33, 42, lambda v: v in sign)
    p.text("OFF", 101, 34, 0x69)
    return p


def main():
    rom = ROM.read_bytes()
    pics = [graffiti(rom), fujiharu(rom), automax(rom)]
    blob, addr = bytearray(), DEST
    lines = ["; generated by tools/scenepics.py: English lettering in scene pictures", "hirom",
             f"org ${DEST:06X} : incbin \"../../build/gfxpics.bin\""]
    for p in pics:
        data = p.tiles()
        packed = gfx2.lzss_encode(data, rom[p.tsrc & 0x3FFFFF])
        assert bytes(gfx2.lzss_decode(packed + b"\0" * 8, 0)[0]) == data
        lines.append(f"org ${0xC00000 | GTABLE + 6 * p.ti:06X} : dl ${addr:06X}    ; entry {p.ti} source")
        blob += packed
        addr += len(packed)
        if getattr(p, "map_changed", False):
            msrc = p.src(p.mi)
            mdata = b"".join(struct.pack("<H", e) for e in p.map)
            mpacked = gfx2.lzss_encode(mdata, rom[msrc & 0x3FFFFF])
            assert bytes(gfx2.lzss_decode(mpacked + b"\0" * 8, 0)[0]) == mdata
            lines.append(f"org ${0xC00000 | GTABLE + 6 * p.mi:06X} : dl ${addr:06X}    ; entry {p.mi} source (map)")
            blob += mpacked
            addr += len(mpacked)
    assert addr <= DEST_END
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "gfxpics.bin").write_bytes(blob)
    (ROOT / "asm" / "gen" / "scenepics.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"scenepics: {len(pics)} pictures, {len(blob)} bytes at ${DEST:06X}")


if __name__ == "__main__":
    main()
