"""VS-mode tuning-points screen ("YOUR POINT", after car select): part names in English.
    python -X utf8 tools/vspoints.py            -> asm/gen/vspoints.asm (run by build.py)
    python -X utf8 tools/vspoints.py --png OUT  preview of the new BG3 map

The screen is one pre-drawn BG3 block (docs/re/graphics.md): file $32:985F (0x19185F: u8 ?, u8 palette count 1,
32 B palette) + block 0x191881 = 32x32 tilemap (0x800 B) then 2bpp tiles from $80 (to $1BF). Load-list entry
at 0x036DCB ({u16 VRAM $4000, 24-bit file}). Names sit in 2-tile-high rows 4, 6, ... 20: left list cols 1-11,
right list cols 17-27; the italic point values (cols 12-14, 28-30) and everything else stay. English is drawn
with the game's own VWF glyphs (tools/mkfont.py), colour 3 like the kana, and tiles are repacked: tiles used
only inside the name areas are reused; VRAM after $1BF is not free on this screen, so the set may not grow.
Names follow the story-mode parts lists (01BDE7, 01C087; glossary)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import z4gfx  # noqa: E402

FILE, BLOCK, LIST_ENTRY = 0x19185F, 0x191881, 0x036DCB
FILE_AT, FILE_END = 0x5FB800, 0x5FC000   # used only if the recompressed block outgrows its slot
FIRST, LIMIT = 0x80, 0x1C0               # tile numbers the block may use
ROWS = range(4, 21, 2)
LEFT = (1, 11, ["Big Turbo", "Medium Turbo", "Small Turbo", "Supercharger", "Hypercharger", "Intercooler",
                "4-Speed MT", "5-Speed MT", "6-Speed MT"])
# Traction C.: the story list's flagged short form (D4); "Traction Control" is 101 px, the area 88 px
RIGHT = (17, 27, ["Bore-Up", "Port Polishing", "ECU Tune", "Aero Tune", "Weight Cut", "Traction C.",
                  "Slick Tires", "Auto Clutch", "Done"])
COLOUR, X0 = 3, 1


def render(text, w):
    import mkfont
    glyphs, widths, _, amap = FONT
    px = [[0] * w for _ in range(16)]
    x = X0
    for ch in text:
        code = int(amap[ch], 16)
        g, adv = glyphs.get(code), widths[code]
        if g:
            for r in range(16):
                for c in range(16):
                    if g[r][c] and x + c < w:
                        px[r][x + c] = COLOUR
        x += adv
    assert x - 1 <= w, f"{text!r} needs {x - 1} px, area {w}"
    return px


def tile(px, cx, top):
    t = bytearray(16)
    for r in range(8):
        for c in range(8):
            v = px[top + r][cx * 8 + c]
            t[2 * r] |= (v & 1) << (7 - c)
            t[2 * r + 1] |= (v >> 1) << (7 - c)
    return bytes(t)


def build(rom):
    data = bytearray(z4gfx.decompress(rom, BLOCK)[0])
    m = data[:0x800]
    tiles = {FIRST + i: bytes(data[0x800 + 16 * i:0x800 + 16 * i + 16]) for i in range((len(data) - 0x800) // 16)}
    area = set()
    for r in ROWS:
        for c0, c1, _ in (LEFT, RIGHT):
            for c in range(c0, c1 + 1):
                area |= {(r, c), (r + 1, c)}
    keep = {(m[2 * i] | m[2 * i + 1] << 8) & 0x3FF for i in range(1024) if divmod(i, 32) not in area}
    blank = bytes(16)
    free = sorted(t for t in tiles if t not in keep)
    by_data = {d: t for t, d in tiles.items() if t in keep}
    for k, (c0, c1, names) in enumerate((LEFT, RIGHT)):
        for r, name in zip(ROWS, names):
            w = (c1 - c0 + 1) * 8
            if name == "Done":   # 終了 was centred in the right list
                tw = render(name, w)
                n = max(c for row in tw for c, v in enumerate(row) if v) + 1
                px = render(name, w)
                shift = (w - n) // 2
                px = [[0] * shift + row[:w - shift] for row in px]
            else:
                px = render(name, w)
            for c in range(c0, c1 + 1):
                for half, top in ((0, 0), (1, 8)):
                    d = tile(px, c - c0, top)
                    if d == blank:
                        t = FIRST                       # $80 is the blank tile
                        assert tiles[FIRST] == blank
                    elif d in by_data:
                        t = by_data[d]
                    else:
                        assert free, "VS points screen: out of tiles"
                        t = free.pop(0)
                        tiles[t] = d
                        by_data[d] = t
                    o = 2 * ((r + half) * 32 + c)
                    hi = m[o + 1] & 0x3C   # keep priority + palette; the kana reused flipped tiles (bits 6-7)
                    m[o], m[o + 1] = t & 0xFF, hi | (t >> 8)
    for t in free:           # unused now: blank them so they compress away
        tiles[t] = blank
    top = max(tiles) + 1
    assert top <= LIMIT
    out = bytes(m) + b"".join(tiles[t] for t in range(FIRST, top))
    return out, len(free)


FONT = None


def main(png=None):
    global FONT
    import mkfont
    FONT = mkfont.build()
    rom = z4gfx.ROM.read_bytes()
    data, spare = build(rom)
    old_end = z4gfx.decompress(rom, BLOCK)[2]
    new = z4gfx.compress(data, rom[BLOCK:BLOCK + 2])
    assert z4gfx.decompress(new)[0] == data
    cpu = lambda off: ((off >> 15) << 16) | 0x8000 | (off & 0x7FFF)
    lines = [f"; generated by tools/vspoints.py - VS points screen block: {old_end - BLOCK} -> {len(new)} B, "
             f"{spare} spare tiles"]
    if len(new) <= old_end - BLOCK:
        lines.append(f"org ${cpu(BLOCK):06X}")
        blob = new
    else:
        lines += [f"org ${cpu(LIST_ENTRY + 2):06X} : dl VsPointsFile", f"org ${FILE_AT:06X}", "VsPointsFile:"]
        blob = rom[FILE:BLOCK] + new
    for i in range(0, len(blob), 32):
        lines.append("db " + ",".join(f"${b:02X}" for b in blob[i:i + 32]))
    if len(new) > old_end - BLOCK:
        lines.append(f"assert pc() <= ${FILE_END:06X}")
    (ROOT / "asm" / "gen" / "vspoints.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[0][2:])
    if png:
        preview(data, rom, png)


def preview(data, rom, out):
    from PIL import Image
    pal = []
    for i in range(4):
        v = rom[FILE + 2 + 2 * i] | rom[FILE + 3 + 2 * i] << 8
        pal.append(((v & 31) * 8, ((v >> 5) & 31) * 8, ((v >> 10) & 31) * 8))
    pal[0] = (0, 0, 64)
    img = Image.new("RGB", (256, 192))
    for i in range(32 * 24):
        r, c = divmod(i, 32)
        e = data[2 * i] | data[2 * i + 1] << 8
        t = e & 0x3FF
        o = 0x800 + 16 * (t - FIRST)
        if not 0 <= t - FIRST < (len(data) - 0x800) // 16:
            continue
        for y in range(8):
            for x in range(8):
                v = ((data[o + 2 * y] >> (7 - x)) & 1) | (((data[o + 2 * y + 1] >> (7 - x)) & 1) << 1)
                img.putpixel((c * 8 + x, r * 8 + y), pal[v])
    img.resize((768, 576), Image.NEAREST).save(out)
    print(out)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None)
