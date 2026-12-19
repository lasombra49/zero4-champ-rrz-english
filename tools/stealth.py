"""Stealth board minigame (Reiko's job) in English: window banners, prompts and the card names.

    python3 -X utf8 tools/stealth.py [--png OUT]   -> asm/gen/stealth.asm (run by build.py)

Three LZ blocks (tools/lz.py codec), loaded through the 6-byte table at $C9:0000 (pointer lo hi bank, ...):
  $CA:F469 (entry at $C9:026A) BG3 2bpp tiles, 256: a 16x16 / 8x16 font, glyph top tile t (t mod 32 < 16), its
           bottom half t + 16; window frame tiles $00 $01 $10 $11, fill $EF; text colour 3 on 2.
  $CB:E578 (entry $C9:0270) the windows' BG3 tilemaps: 32-entry rows, each window 4+ rows with a frame
           (rows 0/3: corner $2401/$A401 at column 1). Text lines are row pairs of glyph tiles.
  $CB:71F7 (entry $C9:0354) 18 card-name images, 128 x 16 2bpp each (16 tiles, then the 16 below), copied to
           the BG3 canvas tiles $100+ when a card list shows.
English: banners and prompts in capitals, one glyph per 8x16 cell (the dialogue font's Latin glyphs centred in
the cell); digits $8B-$8F/$A0-$A4 and YES / NO ($AD-$AF, $C0-$C1) keep the original tiles. Card names in the
dialogue font, proportional. New blocks at $FE:4000 and the three entries point there.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402
import mkfont  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
ENT_FONT, ENT_MAP, ENT_CARDS = 0x09026A, 0x090270, 0x090354
DEST, DEST_END = 0xFE4000, 0xFE8000
FILL, BG, INK = 0xEF, 2, 3
FRAME = {0x00, 0x01, 0x10, 0x11, FILL}
KEEP = {0x8B, 0x8C, 0x8D, 0x8E, 0x8F, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4,      # digits 0-9
        0xAD, 0xAE, 0xAF, 0xC0, 0xC1}                                     # Y E S, N O

NAMES = ["AKAZAWA", "JESSICA", "KINDAI", "CHUN", "SHUTA", "SAKURA", "MUDO", "SAE"]   # あかざわ ジェシカ キンダイ
                                                                                     # チュン しゅうた さくら ムド さえ
# window start row -> lines (one per text row pair, in order) and alignment: "c" centred, or a column number
WINDOWS = {
    0: (["CRIME ALERT!"], "c"),                   # 事件発生
    4: (["ON THE LOOSE"], "c"),                   # 犯人逃走中
    **{8 + 4 * i: ([f"{n} NAPS"], "c") for i, n in enumerate(NAMES)},       # Xはお休み中 (skips a turn)
    **{40 + 4 * i: ([f"GO, {n}!"], "c") for i, n in enumerate(NAMES)},      # Xの番
    72: (["CHASE"], "c"),                         # 追跡
    76: (["CARDS"], "c"),                         # カード
    80: (["ARREST"], "c"),                        # 逮捕
    84: (["FOUND HIM!"], "c"),                    # 犯人発見!
    88: (["NOBODY THERE"], "c"),                  # そこに犯人はいない
    92: (["NO CARDS"], "c"),                      # カードを持ってない
    96: (["PRESS A TO STOP"], 2),                 # Aボタンで止まります (the number grid below stays)
    106: (["ARREST HIM?"], 2),                    # 逮捕しますか? (YES / NO stay)
    136: ([None, "USE", "DISCARD"], 3),           # (card canvas) 使う 捨てる
    146: (["PRESS A TO STOP"], 2),                # Aボタンで止まります (canvas below)
}
CARDS = [None, "1-Step Card", "2-Step Card", "3-Step Card", "4-Step Card", "5-Step Card", "6-Step Card",   # N歩移動カード
         "Tip-Off Card", None, None, "One More Go Card", "Move Stealth Card", "Nap Time Card", "Snatch Card",
         "Lasso", "Doping Card", "Glue Trap Card", "Joke Card"]
# 1-6歩移動 たれこみ (-) (-) もう1回やらせて 敵移動 お休みなさい 横取り 投げ縄 ドーピング とりもち ジョーク


def latin(d):
    glyphs, adv, amap = mkfont.build(d)
    return {ch: (glyphs[code], adv[code] - 1) for ch, code in amap.items()}


def cell(f, ch):
    """8x16 cell, colour 3 on 2: the glyph centred, moved down 1 row (game text rows 2-13)."""
    px = [[BG] * 8 for _ in range(16)]
    if ch != " ":
        g, w = f[ch]
        x0 = (8 - w) // 2
        for y in range(15):
            for x in range(8):
                if g[y] & (0x80 >> x):
                    px[y + 1][x0 + x] = INK
    return px


def enc2(rows):
    out = bytearray()
    for row in rows:
        out.append(sum((p & 1) << (7 - x) for x, p in enumerate(row)))
        out.append(sum((p >> 1) << (7 - x) for x, p in enumerate(row)))
    return bytes(out)


def build_font_map(d, font, maps):
    f = latin(d)
    tiles = bytearray(font)
    chars = sorted({c for lines, _ in WINDOWS.values() for s in lines if s for c in s if c != " "})
    slots = [t for t in range(0xF0) if t % 32 < 16 and not ({t, t + 16} & (FRAME | KEEP))]
    assert len(chars) <= len(slots), f"stealth: {len(chars)} glyphs > {len(slots)} slots"
    where = {}
    for ch, t in zip(chars, slots):
        px = cell(f, ch)
        tiles[16 * t:16 * t + 16] = enc2(px[:8])
        tiles[16 * (t + 16):16 * (t + 16) + 16] = enc2(px[8:])
        where[ch] = t
    m = bytearray(maps)
    get = lambda r, c: struct.unpack_from("<H", m, 2 * (32 * r + c))[0]
    put = lambda r, c, v: struct.pack_into("<H", m, 2 * (32 * r + c), v)
    for r0, (lines, align) in WINDOWS.items():
        assert get(r0, 1) & 0x3FF == 0x01, f"window at row {r0}"
        right = max(c for c in range(32) if get(r0, c) & 0x3FF == 0x01)    # the right corner
        c0, c1 = 2, right - 1
        r = r0 + 1
        for s in lines:
            if s is not None:
                attr = get(r, 1) & 0xE000 & ~0x4000 | 0x2000
                for c in range(c0, c1 + 1):
                    for rr in (r, r + 1):
                        if get(rr, c) & 0x3FF < 0x100:
                            put(rr, c, 0x2000 | FILL)
                x = c0 + (c1 - c0 + 1 - len(s)) // 2 if align == "c" else align
                assert x >= c0 and x + len(s) - 1 <= c1, f"{s!r} does not fit the window at row {r0}"
                for i, ch in enumerate(s):
                    if ch != " ":
                        put(r, x + i, attr | where[ch])
                        put(r + 1, x + i, attr | (where[ch] + 16))
            r += 2
    return bytes(tiles), bytes(m), len(chars)


def card_image(f, s):
    px = [[BG] * 128 for _ in range(16)]
    if s:
        x = 1
        for ch in s:
            if ch == " ":
                x += mkfont.SPACE_W
                continue
            g, w = f[ch]
            for y in range(15):
                for gx in range(8):
                    if g[y] & (0x80 >> gx):
                        assert x + gx < 128, f"{s!r} is wider than the card line"
                        px[y + 1][x + gx] = INK
            x += w + 1
    out = bytearray()
    for half in (0, 8):
        for c in range(16):
            out += enc2([px[half + y][8 * c:8 * c + 8] for y in range(8)])
    return bytes(out), px


def ptr(d, e):
    return d[e + 2] << 16 | d[e + 1] << 8 | d[e]


def main():
    d = ROM.read_bytes()
    blocks = {e: lz.decompress(d, ptr(d, e) & 0x3FFFFF)[0] for e in (ENT_FONT, ENT_MAP, ENT_CARDS)}
    font, maps, n = build_font_map(d, blocks[ENT_FONT], blocks[ENT_MAP])
    f = latin(d)
    imgs = [card_image(f, s) for s in CARDS]
    cards = bytearray(blocks[ENT_CARDS])
    for i, (b, _) in enumerate(imgs):
        if CARDS[i]:
            cards[512 * i:512 * i + 512] = b
    out, addr, lines = [], DEST, ["; generated by tools/stealth.py: Stealth board in English (-> $FE:4000)", "hirom"]
    for e, data in ((ENT_FONT, font), (ENT_MAP, maps), (ENT_CARDS, bytes(cards))):
        assert len(data) == len(blocks[e])
        p = lz.compress(data)
        assert lz.decompress(p + b"\0" * 8, 0)[0] == data
        for i in range(0, len(p), 32):
            lines.append(f"org ${addr + i:06X} : db " + ",".join(f"${b:02X}" for b in p[i:i + 32]))
        lines.append(f"org ${0xC00000 | e:06X} : db ${addr & 0xFF:02X},${addr >> 8 & 0xFF:02X},${addr >> 16:02X}")
        addr += len(p)
    assert addr <= DEST_END
    (ROOT / "asm" / "gen" / "stealth.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"stealth: {n} glyphs, {addr - DEST} bytes at ${DEST:06X}")
    if "--png" in sys.argv:
        from PIL import Image
        pal = {0: (0, 0, 0), 1: (90, 90, 90), 2: (150, 150, 150), 3: (255, 255, 255)}
        im = Image.new("RGB", (256, 16 * len(imgs)))
        for k, (_, px) in enumerate(imgs):
            for y in range(16):
                for x in range(128):
                    im.putpixel((x, 16 * k + y), pal[px[y][x]])
        im.resize((512, 32 * len(imgs)), Image.NEAREST).save(sys.argv[sys.argv.index("--png") + 1])


if __name__ == "__main__":
    main()
