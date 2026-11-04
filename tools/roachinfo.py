"""Roach Panic minigame INFORMATION pages and clear message in English (D19).
    python -X utf8 tools/roachinfo.py [--png OUT]   -> asm/gen/roachinfo.asm (run by build.py)

Roach Panic (ゴキブリパニック, room minigame; warp: warp.py room --var STUB=0x01F733) draws these pages on BG3
from block 0x18F0EE: four 32x32 maps (0x800 B each) over the same 8x8 font as Tank Battle (block 0x1CDAD4,
codes in tools/tankhelp.py CH), entries $14xx. Map 1 = rules (first INFORMATION page), map 2 = controls, map 0
= roach list (roach sprites at x 16 down the left), map 3 = the all-stages-clear message in a dotted frame.
Smoke-bomb icons are 16x16 sprites at fixed spots over the text, so the English leaves those cells empty:
map 1 row 2 cols 18-23, row 12 cols 13-15, row 14 cols 1-3 and 16-18; map 2 rows 5 and 9 cols 17-19.
Kana dakuten rows (between text rows) are cleared; each text cell keeps its row's original attribute."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import z4gfx  # noqa: E402
from tankhelp import CH  # noqa: E402

BLOCK = 0x18F0EE
CH = dict(CH, **{"0": 0x01, "1": 0x02, "2": 0x03, "3": 0x04, "4": 0x05, "5": 0x06, "6": 0x07, "7": 0x08,
                 "8": 0x09, "9": 0x0A})
# map -> (cleared area: rows, cols), lines (row, col, text); "|" marks a cell an icon sprite covers (left empty)
PAGES = {
    1: ((range(1, 28), range(1, 31)), [            # rules
        (2, 2, "SMOKE BOMBS|||||||||||WIPE"),     # cols 13-23 empty: icons at cols 18-20 and 21-23
        (4, 2, "OUT ROACHES. SET A BOMB AND"),
        (6, 2, "ITS SMOKE HURTS THE ROACHES."),
        (8, 2, "THAT IS ONE TURN. A ROACH"),
        (10, 2, "DIES WHEN ITS HP HITS 0."),
        (12, 2, "BOMB RANGE|||| 1 SQUARE."),          # icon at cols 13-15
        (14, 1, "|||2 SQUARES. |||| HITS"),           # icons at cols 1-3 and 16-18
        (16, 2, "TWICE NEXT TO IT. OVERLAPPING"),
        (18, 2, "SMOKE ADDS UP. BOMBS FADE IN"),
        (20, 2, "3 TO 5 TURNS. KILL EVERY"),
        (22, 2, "ROACH TO CLEAR. NO BOMBS LEFT"),
        (24, 2, "WITH ROACHES ALIVE IS A MISS."),
        (26, 2, "100 STAGES. BOMB LIMITS VARY."),
    ]),
    2: ((range(1, 28), range(1, 31)), [            # controls
        (2, 12, "CONTROLS"),
        (5, 4, "A   SET SMALL"), (7, 4, "B   CANCEL"),    # icon at cols 17-19 after SMALL / LARGE
        (9, 4, "X   SET LARGE"),
        (11, 4, "Y   END BOMB SETTING"), (13, 8, "FOR THIS TURN"),
        (15, 4, "R   STAGE SELECT"), (17, 8, "UP 10 STAGES"),
        (19, 4, "L   STAGE SELECT"), (21, 8, "BACK 10 STAGES"),
        (23, 4, "PAD MOVE CURSOR"), (25, 8, "OR PICK A STAGE"),
    ]),
    0: ((range(0, 28), range(4, 31)), [            # roach list: name, HP, moves per turn
        (1, 5, "GERMAN HP 1   MOVES 1"),                 # チャバネ
        (4, 5, "BLACK  HP 2   MOVES 1"),                 # クロゴキ
        (7, 5, "BIG    HP 3   MOVES 2"),                 # デカゴキ
        (10, 5, "FLYER  HP 2   MOVES 1"), (12, 12, "MAY FLY AWAY"),    # トビゴキ とんでにげることがあります
        (15, 5, "NINJA  HP 4   MOVES 3"), (17, 12, "INVISIBLE"),        # ニンジャ すがたがみえません
        (20, 5, "TURBO  HP 3   MOVES 5"),                # ターボ
        (23, 5, "QUEEN  HP 6   MOVES 2"),                # クィーン
        (26, 5, "KING   HP10   MOVES 3"),                # キング
    ]),
    3: ((range(13, 25), range(2, 30)), [           # all 100 stages cleared (inside the frame; lines <= 25 so
                                                   # they keep a column clear of the dotted border)
        (14, None, "CONGRATULATIONS"),
        (16, None, "NOW YOU CAN LIVE IN PEACE"),
        (18, None, "WITH NO ROACHES AROUND."),
        (20, None, "GOKIBURIINA"),                       # 「ごきぶりーな」 (1994 campaign password)
        (22, None, "ENTER IT AS YOUR NAME AND"),         # このパスワードを なまえにゅうりょく したかたに
        (24, None, "GET THE SOUNDTRACK FREE"),           # もれなく ゼロヨンチャンプRR サントラプレゼント中
    ]),
}


def build(rom):
    d = bytearray(z4gfx.decompress(rom, BLOCK)[0])
    assert len(d) == 0x2000
    for mp, ((rows, cols), lines) in PAGES.items():
        attr = {}
        for r in rows:
            for c in cols:
                o = mp * 0x800 + r * 64 + 2 * c
                if d[o] not in (0, 0x0D, 0x0E):
                    attr.setdefault(r, d[o + 1])
                d[o:o + 2] = b"\0\0"
        for r, c, s in lines:
            if c is None:
                c = cols.start + (len(cols) - len(s)) // 2
            assert c >= cols.start and c + len(s) <= cols.stop, f"map {mp} row {r}: {s!r} leaves the page"
            for i, ch in enumerate(s):
                if ch != "|":
                    o = mp * 0x800 + r * 64 + 2 * (c + i)
                    d[o], d[o + 1] = CH[ch], attr.get(r, 0x14) if ch != " " else 0
    return bytes(d)


def main(png=None):
    rom = z4gfx.ROM.read_bytes()
    data = build(rom)
    end = z4gfx.decompress(rom, BLOCK)[2]
    new = z4gfx.compress(data, rom[BLOCK:BLOCK + 2])
    assert z4gfx.decompress(new)[0] == data
    assert len(new) <= end - BLOCK, f"roach info block grew: {len(new)} > {end - BLOCK} (relocation not written)"
    cpu = lambda off: ((off >> 15) << 16) | 0x8000 | (off & 0x7FFF)
    lines = [f"; generated by tools/roachinfo.py - Roach Panic info pages: block {end - BLOCK} -> {len(new)} B",
             f"org ${cpu(BLOCK):06X}"]
    lines += ["db " + ",".join(f"${b:02X}" for b in new[i:i + 32]) for i in range(0, len(new), 32)]
    (ROOT / "asm" / "gen" / "roachinfo.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[0][2:])
    if png:
        from PIL import Image
        font = z4gfx.decompress(rom, 0x1CDAD4)[0]
        img = Image.new("RGB", (2 * 264, 2 * 256), (0, 0, 70))
        for mp in range(4):
            ox, oy = (mp % 2) * 264, (mp // 2) * 256
            for r in range(32):
                for c in range(32):
                    t = data[mp * 0x800 + r * 64 + 2 * c]
                    for y in range(8):
                        a, b = font[t * 16 + 2 * y], font[t * 16 + 2 * y + 1]
                        for x in range(8):
                            if ((a | b) >> (7 - x)) & 1:
                                img.putpixel((ox + c * 8 + x, oy + r * 8 + y), (255, 120, 120))
        img.resize((img.width * 2, img.height * 2), Image.NEAREST).save(png)
        print(png)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None)
