"""Staff credits (after the ending) in English (D3; names and roles as RR's D16 where the same people appear).

    python3 -X utf8 tools/credits.py [--png OUT]   -> asm/gen/credits.asm (run by build.py)

The credits scroll on BG2 (mode 4, 2bpp; tiles at VRAM word $6000, map at $5800, a 64-row ring) from two LZ
blocks of the system-1 table ($C5:0000, tools/lz.py): #102 $C0:6BB0 = the 2bpp tiles (7776 B, 486 tiles, a 16x16
kanji/kana font), #103 $C0:79E0 = the tilemap (4352 B = 68 rows of 32 entries, $2000 | tile). The routine at
$84:D0A2 copies the block's rows in order, two per 16-px line (34 lines), with its own pauses between lines, so
the screen order is the block order. English: each line is drawn with the dialogue font's Latin glyphs
(tools/mkfont.py) in the original's style (fill colour 3, a shading run 2, 1 to its right), cut into 8x8 tiles,
deduplicated (tile 0 blank). The two new blocks go to $FE:2000 and entries 102 / 103 point there.
Names: Western order (D1), Hepburn without macrons; readings as RR (docs/decisions.md D16) where shared.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402
import mkfont  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
TABLE = 0x050000
FONT_IDX, MAP_IDX = 102, 103
DEST = 0xFE2000
DEST_END = 0xFF0000
ORIG_TILES = 486                # the original's count (the block is padded to at least that)
MAX_TILES = ORIG_TILES          # more overruns the ending picture's tiles (BG1) in VRAM: tested 2026-11-12
ROLE_R, NAME_X = 120, 128       # role labels end by x=120, names start at x=128 (tile columns)
MAX_X = 248

# one entry per 16-px line, block order (34). ("Role", "Name"); ("", "Name") a name alone; ("@C", text) centred;
# ("@L", text) the company block, left-aligned at a common x that centres its widest line.
LINES = [
    ("@C", "Planning"),                    # 企画
    ("@C", "Yutaka Kaminaga"),             # 神長 豊
    ("@C", "Scenario"),                    # 脚本
    ("@C", "Yutaka Kaminaga"),             # 神長 豊
    ("Music", "Kennosuke Suemura"),        # ミュージック 末村 謙之輔
    ("SE & Arrangement", "Kennosuke Suemura"),  # SE&アレンジ 末村 謙之輔
    ("", "H.P.E."),                        # H・P・E
    ("", "Hirokazu Sudo"),                 # 須藤 洋和
    ("Music Production", "Studio PJ"),     # 音楽制作 Studio PJ
    ("Conductor", "Takashi Sugawara"),     # コンダクター 菅原 尚志
    ("Promoter", "Kaoru Murohoshi"),       # プロモーター 室星 薫
    ("SP Visuals", "Yasuhiro Yamaguchi"),  # SPビジュアル 山口 靖浩
    ("", "Keiji Kanagawa"),                # 金川 恵治
    ("", "Hideaki Tateno"),                # 館野 英昭
    ("", "Toshiaki Hara"),                 # 原 俊明
    ("", "Ryoji Takase"),                  # 高瀬 亮爾
    ("", "Hajime Todoroki"),               # 轟 一
    ("Assistants", "Daisuke Fujii"),       # アシスタント 藤井 大輔
    ("", "Kenichiro Ishii"),               # 石井 健一郎
    ("", "Hiroshi Kato"),                  # 加藤 宙
    ("", "Junko Mao"),                     # 真尾 順子
    ("@C", "Special Thanks"),              # 協力
    ("@L", "Toyota Motor Corporation"),    # トヨタ自動車株式会社
    ("@L", "Nissan Motor Co., Ltd."),      # 日産自動車株式会社
    ("@L", "Mitsubishi Motors Corporation"),  # 三菱自動車工業株式会社
    ("@L", "Honda Motor Co., Ltd."),       # 本田技研工業株式会社
    ("@L", "Mazda Motor Corporation"),     # マツダ株式会社
    ("@L", "Fuji Heavy Industries Ltd."),  # 富士重工業株式会社
    ("@L", "Mitsuoka Motor Co., Ltd."),    # 株式会社光岡自動車
    ("@C", "Producer"),                    # プロデューサー
    ("@C", "Yoshihiko Matsuki"),           # 松木 吉彦
    ("@C", "Produced by"),                 # 制作
    ("@C", "Media Rings Corporation"),     # 株式会社メディアリング
    ("@C", "THE END"),                     # FIN
]
assert len(LINES) == 34


def font(d):
    glyphs, adv, amap = mkfont.build(d)
    f = {ch: (glyphs[code], adv[code]) for ch, code in amap.items()}
    f[" "] = (None, mkfont.SPACE_W)
    return f


def text_w(f, s):
    return sum(f[ch][1] for ch in s) + 1               # advances (ink + 1) + the shading run at the end


def draw(px, f, s, x0):
    x = x0
    for ch in s:
        g, w = f[ch]
        if g:
            for y in range(16):
                for gx in range(8):
                    if g[y] & (0x80 >> gx):
                        assert 0 <= x + gx < 254, f"{s!r}: ink past the line"
                        px[y][x + gx] = 3
        x += w
    return x


def shade(px):
    for y in range(16):
        row = px[y]
        for x in range(255, -1, -1):
            if row[x] == 3:
                if x + 1 < 256 and row[x + 1] == 0:
                    row[x + 1] = 2
                if x + 2 < 256 and row[x + 2] == 0:
                    row[x + 2] = 1


def words(px, f, s, x):
    """Draw s with every word starting on an 8-px tile boundary (a space is 3 px, then up to the next column),
    so repeated words reuse their tiles: the line set must fit the original's 486 tiles. px None = measure."""
    for i, w in enumerate(s.split(" ")):
        if i:
            x += 6
        x = (x + 7) // 8 * 8
        x = draw(px, f, w, x) if px is not None else x + text_w(f, w) - 1
    return x + 1


def line_pixels(f, spec, left):
    a, b = spec
    px = [[0] * 256 for _ in range(16)]
    if a == "@C":
        x = (256 - words(None, f, b, 0)) // 16 * 8
    elif a == "@L":
        x = left
    else:
        if a:
            words(px, f, a, (ROLE_R - words(None, f, a, 0)) // 8 * 8)
        x = NAME_X
    end = words(px, f, b, x)
    assert end <= MAX_X, f"{b!r} ends at x={end} (> {MAX_X})"
    shade(px)
    return px


def enc2(t):
    out = bytearray()
    for row in t:
        out.append(sum((p & 1) << (7 - x) for x, p in enumerate(row)))
        out.append(sum((p >> 1) << (7 - x) for x, p in enumerate(row)))
    return bytes(out)


def build(d):
    f = font(d)
    left = (256 - max(words(None, f, b, 0) for a, b in LINES if a == "@L")) // 16 * 8
    tiles, index, rows = [bytes(16)], {bytes(16): 0}, []
    images = []
    for spec in LINES:
        px = line_pixels(f, spec, left)
        images.append(px)
        for half in (0, 8):
            row = []
            for c in range(32):
                t = enc2([px[half + y][c * 8:c * 8 + 8] for y in range(8)])
                if t not in index:
                    index[t] = len(tiles); tiles.append(t)
                row.append(0x2000 | index[t])
            rows.append(row)
    assert len(tiles) <= MAX_TILES, f"credits: {len(tiles)} tiles (> {MAX_TILES})"
    tdata = b"".join(tiles).ljust(ORIG_TILES * 16, b"\0")
    mdata = b"".join(struct.pack("<32H", *r) for r in rows)
    return tdata, mdata, len(tiles), images


def main():
    d = ROM.read_bytes()
    tdata, mdata, n, images = build(d)
    old = {i: lz.decompress(d, ((d[TABLE + 6 * i + 2] & 0x3F) << 16) | d[TABLE + 6 * i + 1] << 8 | d[TABLE + 6 * i])[0]
           for i in (FONT_IDX, MAP_IDX)}
    assert len(old[MAP_IDX]) == len(mdata), "credits: tilemap size changed"
    pf, pm = lz.compress(tdata), lz.compress(mdata)
    assert lz.decompress(pf + b"\0" * 8, 0)[0] == tdata and lz.decompress(pm + b"\0" * 8, 0)[0] == mdata
    a_font, a_map = DEST, DEST + len(pf)
    assert a_map + len(pm) <= DEST_END
    lines = ["; generated by tools/credits.py: staff credits in English (blocks #102 / #103 -> $FE:2000)", "hirom"]
    for addr, data in ((a_font, pf), (a_map, pm)):
        for i in range(0, len(data), 32):
            lines.append(f"org ${addr + i:06X} : db " + ",".join(f"${b:02X}" for b in data[i:i + 32]))
    for idx, addr in ((FONT_IDX, a_font), (MAP_IDX, a_map)):
        lines.append(f"org ${0xC00000 | (TABLE + 6 * idx):06X} : db ${addr & 0xFF:02X},${addr >> 8 & 0xFF:02X},"
                     f"${addr >> 16:02X}")
    (ROOT / "asm" / "gen" / "credits.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"credits: {n} tiles, {len(pf) + len(pm)} bytes at ${DEST:06X}")
    if "--png" in sys.argv:
        from PIL import Image
        im = Image.new("RGB", (256, 16 * len(images)), (20, 30, 90))
        pal = [(20, 30, 90), (60, 60, 120), (170, 170, 200), (255, 255, 255)]
        for k, px in enumerate(images):
            for y in range(16):
                for x in range(256):
                    if px[y][x]:
                        im.putpixel((x, 16 * k + y), pal[px[y][x]])
        im.resize((512, 32 * len(images)), Image.NEAREST).save(sys.argv[sys.argv.index("--png") + 1])


if __name__ == "__main__":
    main()
