"""Staff credits (after the win ending) in English (D3).
    python -X utf8 tools/credits.py [--png OUT]   -> asm/gen/credits.asm (run by build.py)

The credits scroll on BG3 (2bpp, tiles and map at VRAM word $4000) from file $36:CDB8 (0x1B4DB8: u8, u8 palette
count 1, 32 B palette, block 0x1B4DDA), loaded at VRAM $3C00 by load list $0A:FE07 (index 2 of $0A:FDEC) in the
credits routine $0A:F703. The block is 0x1800 B of tilemap rows, then 2bpp tiles from tile $100 (block 0x1800).
The line list $0A:FA2F (178 u16, one per 16 px line, ends at the first value < $8000): value - $8000 = v, the
line's top tilemap row is block offset 2*v and its bottom row 2*v + 0x40 (32 entries each, priority, palette 0).
The 47 distinct lines are v = 0x40*k (k = 1..47); v = 0 is the blank line. Tile $30F stays blank (blank rows use
it). Glyph style of the original: white fill (colour 3), 1 px dark outline (colour 1), grey (2) not needed.
Letters are the dialogue font's Latin glyphs (tools/mkfont.py) with an outline, so the credits match the UI.
Names: Western order (D1), Hepburn without macrons, official romaji where known (D2; see docs/decisions.md D16)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import z4gfx  # noqa: E402

FILE = 0x1B4DB8
BLOCK = 0x1B4DDA
PTR = 0x057E09            # 24-bit pointer to FILE in load list $0A:FE07 (only reference)
LIST = 0x057A2F
BLANK = 0x30F
TILE0 = 0x100
TILE_END = 0x400          # the original uses tiles $100-$365; $366-$3FF (VRAM $5B30-$5FFF, OBJ from $6000) hold
                          # leftovers of the previous scene. The block decompresses first, to $7F:0000, and the
                          # credits' other 3 files follow it (to $7F:AB20 originally): growing shifts them into
                          # stale WRAM (the crowd scene's graphics, to $7F:BF3F), unread during the credits.
ROWS = 0x1800
RELOC = 0x2FC800          # $5F:C800, only used if the block outgrows its slot
RELOC_END = 0x2FD800
ROLE_R, NAME_X = 96, 108  # role labels end at x=96, names start at x=108 (the widest pair is centred)

# One entry per line k = 1..47, in block order (the screen order is the line list's: e.g. k 30, Tateno, scrolls
# under SP Team A, as in the original; each slot keeps its Japanese line's name, so the order is unchanged). ("Role", "Name") pairs a right-aligned role with a name;
# ("", "Name") a name alone; ("@C", text) centred; ("@L24", text) left at x=24 (the company block, left-aligned
# like the original's; 24 centres its widest line, Mitsubishi).
LINES = [
    ("Planning", "Yutaka Kaminaga"),       # 企画 神長 豊
    ("Scenario", "Yutaka Kaminaga"),       # 脚本 神長 豊
    ("Program", "Ryoichi Sato"),           # プログラム 佐藤 良一
    ("", "Hiroshi Kato"),                  # 加藤 宙
    ("Graphics", "Koji Eto"),              # グラフィック 衛藤 浩二
    ("", "Takeru Abe"),                    # アベ タケル
    ("", "Kenichi Kumakura"),              # 熊倉 賢一
    ("", "Fumiaki Tatesako"),              # 立迫 文明
    ("", "Ippei Tamaki"),                  # 玉置 一平
    ("Sound", "Katsuhiro Hayashi"),        # サウンド 林 克洋
    ("", "Joji Iijima"),                   # 飯島 文治
    ("SP Chief", "Takashi Sugawara"),      # SP 総括 菅原 尚志
    ("SP Team A", "Yasuhiro Yamaguchi"),   # SP Aチーム 山口 靖浩
    ("", "Keiji Kanagawa"),                # 金川 恵治
    ("", "Yuzo Yamamoto"),                 # 山本 雄三
    ("SP Team B", "Toshiaki Hara"),        # SP Bチーム 原 俊明
    ("", "Ryoji Takase"),                  # 高瀬 亮爾
    ("", "Akira Kayamoto"),                # 嘉屋本 暁
    ("", "Kei Brand"),                     # ケイ・ブランド
    ("Director", "Yasunori Iseki"),        # ディレクター 井関 靖典
    ("Assistants", "Yasuhiko Kobayashi"),  # アシスタント 小林 靖彦
    ("", "Junko Mao"),                     # 真尾 順子
    ("", "Kazumi Wada"),                   # 和田 一美
    ("", "Miho Hayashi"),                  # 林 美穂
    ("", "Shoji Mao"),                     # 真尾 晶二
    ("", "Akio Okawa"),                    # 大川 顕央
    ("", "Kazuya Yukino"),                 # 雪野 和哉
    ("", "Shuichi Maki"),                  # 真木 修一
    ("", "Hitoshi Kuga"),                  # 久我 仁志
    ("", "Hideaki Tateno"),                # 舘野 英昭
    ("@C", "Special Thanks"),              # 協力
    ("@L24", "Toyota Motor Corporation"),  # トヨタ自動車株式会社
    ("@L24", "Nissan Motor Co., Ltd."),    # 日産自動車株式会社
    ("@L24", "Mitsubishi Motors Corporation"),  # 三菱自動車工業株式会社
    ("@L24", "Mazda Motor Corporation"),   # マツダ株式会社
    ("@L24", "Honda Motor Co., Ltd."),     # 本田技研工業株式会社
    ("@C", "Research Support"),            # 取材協力
    ("@L24", "Pro Street"),                # プロストリート
    ("@L56", "Racing Team"),               # 　レーシングチーム
    ("@L24", "Road Runner"),               # ロードランナー
    ("@L56", "Racing Club"),               # 　レーシングクラブ
    ("@C", "Supervisor"),                  # 監督
    ("@C", "Yutaka Kaminaga"),             # 神長 豊
    ("@C", "Producer"),                    # プロデューサー
    ("@C", "Yoshihiko Matsuki"),           # 松木 吉彦
    ("@C", "Produced by"),                 # 制作
    ("@C", "Media Rings Corporation"),     # 株式会社メディアリング
]
assert len(LINES) == 47
MAX_X = 248   # keep 8 px clear of the right edge


def glyph_font():
    import mkfont
    glyphs, widths, _, ascii_map = mkfont.build()
    out = {}
    for ch, code in ascii_map.items():
        if len(code) == 2:
            c = int(code, 16)
            out[ch] = (glyphs.get(c), widths[c])
    a = [row[:] for row in out["A"][0]]   # the game's A has a 1 px spike over the apex (row 3), which the
    a[3] = [0] * 16                       # outline turns into a mark like an umlaut; start it at T's height
    out["A"] = (a, out["A"][1])
    out[" "] = (None, 4)
    return out


def text_w(font, s):
    return sum(font[ch][1] + 1 for ch in s) - 1   # advance = ink + 2 (room for both outlines)


def draw(px, font, s, x0):
    x = x0
    for ch in s:
        g, w = font[ch]
        if g:
            for y in range(16):   # font ink is rows 3-15 (descenders); up 2 -> 1-13, outline 0-14
                for gx in range(w - 1):
                    if g[y][gx]:
                        assert 0 < x + gx < 255 and 2 < y, f"{s!r}: ink at the line edge"
                        px[y - 2][x + gx] = 3
        x += w + 1
    return x


def outline(px):
    for y in range(16):
        for x in range(256):
            if px[y][x] == 0 and any(px[yy][xx] == 3 for yy in (y - 1, y, y + 1) for xx in (x - 1, x, x + 1)
                                     if 0 <= yy < 16 and 0 <= xx < 256):
                px[y][x] = 1


def line_pixels(font, spec):
    a, b = spec
    px = [[0] * 256 for _ in range(16)]
    if a.startswith("@C"):
        x = (256 - text_w(font, b)) // 2
    elif a.startswith("@L"):
        x = int(a[2:])
    else:
        if a:
            draw(px, font, a, ROLE_R - text_w(font, a))
        x = NAME_X
    end = draw(px, font, b, x)
    assert end - 2 <= MAX_X, f"{b!r} ends at x={end - 2} (> {MAX_X})"
    outline(px)
    return px


def enc2(t):
    out = bytearray()
    for row in t:
        out.append(sum((p & 1) << (7 - x) for x, p in enumerate(row)))
        out.append(sum((p >> 1) << (7 - x) for x, p in enumerate(row)))
    return bytes(out)


def build(rom):
    old = z4gfx.decompress(rom, BLOCK)[0]
    ntiles = (len(old) - ROWS) // 16
    font = glyph_font()
    blank = bytes(16)
    data = bytearray(ROWS + 16 * (TILE_END - TILE0))
    got, nxt = {blank: BLANK}, TILE0
    rows = bytearray()
    for k in range(48):
        px = line_pixels(font, LINES[k - 1]) if k else [[0] * 256 for _ in range(16)]
        for half in (0, 1):
            for c in range(32):
                t = enc2([px[half * 8 + y][c * 8:c * 8 + 8] for y in range(8)])
                if t not in got:
                    if nxt == BLANK:
                        nxt += 1
                    got[t] = nxt
                    o = ROWS + 16 * (nxt - TILE0)
                    data[o:o + 16] = t
                    nxt += 1
                e = 0x2000 | got[t]
                rows += bytes((e & 0xFF, e >> 8))
    assert nxt <= TILE_END, f"credits: {nxt - TILE0} tiles > {TILE_END - TILE0}"
    data[:ROWS] = rows
    size = max(len(old), ROWS + 16 * (nxt - TILE0))   # keep tile $30F (blank) inside the block
    size = (size + 31) // 32 * 32
    return bytes(data[:size]), nxt - TILE0, ntiles


def check_list(rom):
    vals, o = [], LIST
    while (v := rom[o] | rom[o + 1] << 8) >= 0x8000:
        vals.append(v - 0x8000)
        o += 2
    # every value is v = 0x40*k; k = 29 (久我 仁志) is drawn in the block but never listed, in the original too
    assert set(vals) == {0x40 * k for k in range(48)} - {0x740}, "credits line list changed"


def main(png=None):
    rom = z4gfx.ROM.read_bytes()
    check_list(rom)
    data, used, total = build(rom)
    end = z4gfx.decompress(rom, BLOCK)[2]
    new = z4gfx.compress(data, rom[BLOCK:BLOCK + 2])
    assert z4gfx.decompress(new)[0] == data
    cpu = lambda off: ((off >> 15) << 16) | 0x8000 | (off & 0x7FFF)
    head = f"; generated by tools/credits.py - English staff credits: {used} tiles (original {total}), block {end - BLOCK} -> {len(new)} B"
    lines = [head]
    if len(new) <= end - BLOCK:
        lines.append(f"org ${cpu(BLOCK):06X}")
        body = new
    else:   # move the whole file (header + palette + block) and repoint the load list
        hdr = rom[FILE:BLOCK]
        assert RELOC + len(hdr) + len(new) <= RELOC_END, "credits file does not fit at $5F:C800"
        lines += [f"org ${cpu(PTR):06X} : dl ${cpu(RELOC):06X}", f"org ${cpu(RELOC):06X}"]
        body = hdr + new
    lines += ["db " + ",".join(f"${b:02X}" for b in body[i:i + 32]) for i in range(0, len(body), 32)]
    (ROOT / "asm" / "gen" / "credits.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(head[2:])
    if png:
        from PIL import Image
        font = glyph_font()
        pal = [(0, 0, 40), (40, 40, 40), (115, 115, 115), (255, 255, 255)]
        img = Image.new("RGB", (256, 47 * 18), (60, 0, 0))
        for k, spec in enumerate(LINES):
            for y, row in enumerate(line_pixels(font, spec)):
                for x, p in enumerate(row):
                    img.putpixel((x, k * 18 + y), pal[p])
        img.resize((512, 47 * 36), Image.NEAREST).save(png)
        print(png)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None)
