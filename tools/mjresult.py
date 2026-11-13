"""Mahjong hand-result screen in English: yaku list, score line, seats, game-end and penalty banners.

    python3 -X utf8 tools/mjresult.py [--png OUT]  -> build/gfxmjresult.bin + asm/gen/mjresult.asm (run by build.py)

The result screen is BG3 text, 2bpp, colour 3, font = system-1 LZ block #36 ($C6:EEF3, 470 tiles, VRAM word
$1000; VRAM is free up to $2000, so the block may grow to 512 tiles). Words are runs of 8 x 16 cells (top and
bottom tile) kept as BG map entries in bank $C3:
  $C3:0380  seats strip, 2 rows x 32 cells (自家 下家 対面 上家, 8 cells each), MVN'd to $7F:5D00
  $C3:04C0  yaku names, 47 entries of 8 top + 8 bottom words (index n at $04C0 + 32n, read at $C3:72DD)
  $C3:0C20  limit names (満貫 跳満 倍満 三倍満 役満 倍役満), 32-byte records of 6 top + 6 bottom words, MVN'd to
            $7F:5C9E / $5CDE by $C3:88AE (12 bytes each): widened here to 8 + 8 words (MVN lengths patched)
  $C3:0CE0  four 2 x 32 strips: 半荘終了, 一荘終了, ヤキトリ, ウマ
Single kanji labels the code writes as constants (LDA #$21xx): 符 $19B, 飜 $19F, 点 $1A3, 子 $1A7 / 親 $1AB (2 x 2
tiles each), 倍 $18D / 役 $18F / 満 $187 (the yaku list's limit column: 役満, 倍役満), and 8-px labels ドラ $1AF+$1B0,
ウラ $1B1+$1B0, ロン $1B8+$1B9, ツモ $1B4+$1B5 (SELF: TSUMO does not fit two cells): repainted in place.
English: romanized mahjong terms (the usual English names), in condensed capitals two per 8-px cell (3 px wide,
9 rows; 5 rows for the 8-px labels); a letter pair is one top + one bottom tile, cached, so each pair is drawn
once. Pair tiles go into tiles only the rewritten Japanese used (none the untouched rows $0400-$04BF or a code
constant reaches) and the free tiles $1D6-$1FF. The new font goes to $F8:0000 and table entry 36 points there.
"""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402
import vsplates  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
TABLE = 0x050000
IDX = 36
DEST, DEST_END = 0xF80000, 0xF82000
NTILES, MAXTILES = 470, 512
ATTR = 0x2000
SEATS = 0x030380
YAKU, NYAKU = 0x0304C0, 47
LIMITS, NLIMITS = 0x030C20, 6
STRIPS = 0x030CE0
KEEP = (0x030400, 0x0304C0)            # rows of unknown use, left as they are
MVN_LEN = (0x0388B2, 0x0388BB)         # LDA #$000B before the two MVNs of the limit name
YAKU_EN = ["RIICHI", "DOUBLE RIICHI", "IPPATSU", "TANYAO", "PINFU", "IIPEIKOU", "CHIITOITSU", "TOITOI",
           "SANANKOU", "SANKANTSU", "SANSHOKU DOUKOU", "SANSHOKU", "ITTSU", "CHANTA", "SHOUSANGEN",
           "NAGASHI MANGAN", "SUUANKOU", "SUUANKOU TANKI", "SUUKANTSU", "DAISANGEN", "SHOUSUUSHII", "DAISUUSHII",
           "TSUUIISOU", "CHINROUTOU", "RYUUIISOU", "KOKUSHI MUSOU", "KOKUSHI 13-WAIT", "CHUUREN POUTOU",
           "JUNSEI CHUUREN", "TENHOU", "CHIIHOU", "HONROUTOU", "RYANPEIKOU", "JUNCHAN", "HONITSU", "CHINITSU",
           "CHANKAN", "RINSHAN KAIHOU", "HAITEI", "HOUTEI", "TSUMO", "YAKUHAI", "DORA", "DAISHARIN",
           "SHIISAN BUUTAA", "PAARENCHAN", "OTHER"]
LIMITS_EN = ["MANGAN", "HANEMAN", "BAIMAN", "SANBAIMAN", "YAKUMAN", "DBL YAKUMAN"]
SEATS_EN = ["YOU", "RIGHT", "ACROSS", "LEFT"]
STRIPS_EN = ["GAME OVER", "GAME OVER", "YAKITORI", "UMA"]
# in place: (top-left tile of a 2 x 2 kanji, text of 4 characters)
INPLACE = [(0x19B, " FU "), (0x19F, " HAN"), (0x1A3, " PTS"), (0x1A7, " KO "), (0x1AB, "OYA "), (0x18D, "DBL "),
           (0x18F, "YAKU"), (0x187, "MAN ")]
INPLACE8 = [(0x1B8, "RO"), (0x1B9, "N "),     # 8-px labels
            (0x1B4, "SE"), (0x1B5, "LF")]     # ツモ under the winning tile: TSUMO does not fit 2 cells
# ドラ / ウラ: the indicator tile covers the label from its 13th pixel, and ラ ($1B0) is shared: letters set
# edge to edge, DORA = D O R(0-1) | R(2) A in $1AF | $1B0, URA = . U R(0-1) | R(2) A in $1B1 | $1B0
DORA_URA = {0x1AF: [(0, "D"), (3, "O"), (6, "R")], 0x1B0: [(-2, "R"), (1, "A")], 0x1B1: [(3, "U"), (6, "R")]}
INPLACE_BOTTOM = {0x18D: 0x197, 0x18F: 0x199, 0x187: 0x191}   # 倍 役 満: bottoms elsewhere; others t + 2

N9 = {k: (v[:2] + v[1:6] + v[5:] if len(v) == 7 else v) for k, v in vsplates.C9.items() if len(v[0]) == 3}
N9.update({
    "M": ["#.#", "###", "###", "###", "#.#", "#.#", "#.#", "#.#", "#.#"],
    "W": ["#.#", "#.#", "#.#", "#.#", "#.#", "###", "###", "###", "#.#"],
    "J": ["..#", "..#", "..#", "..#", "..#", "..#", "#.#", "#.#", ".#."],
    "N": ["##.", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#"],
    "V": ["#.#", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#", ".#.", ".#."],
    "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "3": ["##.", "..#", "..#", "..#", ".#.", "..#", "..#", "..#", "##."],
    "-": ["...", "...", "...", "...", "###", "...", "...", "...", "..."],
    " ": ["..."] * 9,
})
N5 = dict(vsplates.C5)
N5.update({" ": ["..."] * 5, "N": ["##.", "#.#", "#.#", "#.#", "#.#"], "M": ["#.#", "###", "###", "#.#", "#.#"],
           "A": [".#.", "#.#", "###", "#.#", "#.#"], "F": ["###", "#..", "##.", "#..", "#.."]})


def block(d):
    o = TABLE + 6 * IDX
    return bytearray(lz.decompress(d, (d[o + 2] & 0x3F) << 16 | d[o + 1] << 8 | d[o])[0])


def tile2(rows):
    """8 x 8 colour-3 bitmap rows (strings of '#'/'.') -> 2bpp tile."""
    t = bytearray(16)
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            if v == "#":
                t[2 * y] |= 0x80 >> x
                t[2 * y + 1] |= 0x80 >> x
    return bytes(t)


def pair_rows(pair, font, height, top):
    """Two letters in an 8-px cell (x 0-2 and 4-6), as `height` pixel rows with the glyphs from row `top`."""
    rows = ["." * 8 for _ in range(height)]
    for k, ch in enumerate(pair):
        g = font[ch]
        for r, line in enumerate(g):
            y = top + r
            row = list(rows[y])
            for c, v in enumerate(line):
                if v == "#":
                    row[4 * k + c] = "#"
            rows[y] = "".join(row)
    return rows


def cells(text):
    text = text if len(text) % 2 == 0 else text + " "
    return [text[i:i + 2] for i in range(0, len(text), 2)]


def code_constants(rom):
    out = set()
    for m in re.finditer(rb"[\xa9\xa2\xa0](.)([\x20\x21\x60\x61\xa0\xa1\xe0\xe1])", rom[0x30000:0x40000], re.S):
        if not 0x0380 <= m.start() < 0x0EE0:
            out.add((m.group(1)[0] | m.group(2)[0] << 8) & 0x3FF)
    return out


def build(rom):
    font = block(rom)
    font += bytes(16 * (MAXTILES - NTILES))
    data = bytearray(rom[0x030000:0x031000])            # $C3:0000-0FFF, edited and written back as a whole
    w = lambda a: struct.unpack_from("<H", data, a - 0x030000)[0]
    pw = lambda a, v: struct.pack_into("<H", data, a - 0x030000, v)
    rewritten = [(SEATS, SEATS + 128), (YAKU, YAKU + 32 * NYAKU), (LIMITS, LIMITS + 32 * NLIMITS),
                 (STRIPS, STRIPS + 4 * 128)]
    old = {w(a) & 0x3FF for lo, hi in rewritten for a in range(lo, hi, 2) if w(a)}
    keep = {w(a) & 0x3FF for a in range(*KEEP, 2) if w(a)} | code_constants(rom) | {0}
    keep |= {t + k for t, _ in INPLACE for k in (0, 1)} | {b + k for b in INPLACE_BOTTOM.values() for k in (0, 1)}
    keep |= {t + 2 + k for t, _ in INPLACE if t not in INPLACE_BOTTOM for k in (0, 1)} | {t for t, _ in INPLACE8} | set(DORA_URA)
    free = sorted((old - keep) & set(range(NTILES))) + list(range(NTILES, MAXTILES))
    cache = {}

    def pair_tiles(pair):
        if pair == "  ":
            return 0, 0
        if pair not in cache:
            rows = pair_rows(pair, N9, 16, 4)
            a, b = free.pop(0), free.pop(0)
            font[a * 16:a * 16 + 16] = tile2(rows[:8])
            font[b * 16:b * 16 + 16] = tile2(rows[8:])
            cache[pair] = (a, b)
        return cache[pair]

    def put_run(top_at, bottom_at, text, ncells, align="l"):
        cs = cells(text)
        assert len(cs) <= ncells, text
        lead = 0 if align == "l" else (ncells - len(cs)) // 2
        for i in range(ncells):
            pr = cs[i - lead] if 0 <= i - lead < len(cs) else "  "
            a, b = pair_tiles(pr)
            pw(top_at + 2 * i, ATTR | a if pr != "  " else ATTR)
            pw(bottom_at + 2 * i, ATTR | b if pr != "  " else ATTR)

    for k, s in enumerate(SEATS_EN):                         # 2 rows x 32: four 8-cell blocks
        put_run(SEATS + 16 * k, SEATS + 64 + 16 * k, s, 8, "c")
    for n, s in enumerate(YAKU_EN):
        put_run(YAKU + 32 * n, YAKU + 32 * n + 16, s, 8)
    for n, s in enumerate(LIMITS_EN):
        put_run(LIMITS + 32 * n, LIMITS + 32 * n + 16, s, 8, "c")
    for k, s in enumerate(STRIPS_EN):                        # centred where the Japanese word was
        base = STRIPS + 128 * k
        used = [c for c in range(32) if w(base + 2 * c) or w(base + 64 + 2 * c)]
        mid = (used[0] + used[-1] + 1) / 2
        n = len(cells(s))
        c0 = max(0, min(32 - n, round(mid - n / 2)))
        for c in range(32):
            pw(base + 2 * c, 0)
            pw(base + 64 + 2 * c, 0)
        put_run(base + 2 * c0, base + 64 + 2 * c0, s, n)
    for t, s in INPLACE:
        top = pair_rows(s[:2], N9, 16, 4), pair_rows(s[2:], N9, 16, 4)
        bot = INPLACE_BOTTOM.get(t, t + 2)
        for k in (0, 1):
            font[(t + k) * 16:(t + k) * 16 + 16] = tile2(top[k][:8])
            font[(bot + k) * 16:(bot + k) * 16 + 16] = tile2(top[k][8:])
    for t, s in INPLACE8:
        font[t * 16:t * 16 + 16] = tile2(pair_rows(s, N5, 8, 2))
    for t, letters in DORA_URA.items():
        rows = [["."] * 8 for _ in range(8)]
        for x0, ch in letters:
            for r, line in enumerate(N5[ch]):
                for c, v in enumerate(line):
                    if v == "#" and 0 <= x0 + c < 8:
                        rows[2 + r][x0 + c] = "#"
        font[t * 16:t * 16 + 16] = tile2(["".join(r) for r in rows])
    return bytes(font), bytes(data), len(cache), len(free)


def main():
    rom = ROM.read_bytes()
    font, data, npairs, left = build(rom)
    packed = lz.compress(font)
    assert lz.decompress(packed + b"\0" * 8, 0)[0] == font
    assert DEST + len(packed) <= DEST_END
    orig = rom[0x030000:0x031000]
    lines = ["; generated by tools/mjresult.py: mahjong result screen in English (font sys1 #36, strings $C3)",
             "hirom", f"org ${DEST:06X} : incbin \"../../build/gfxmjresult.bin\"",
             f"org ${0xC00000 | TABLE + 6 * IDX:06X} : db ${DEST & 0xFF:02X},${DEST >> 8 & 0xFF:02X},${DEST >> 16:02X}"]
    for at in MVN_LEN:
        assert rom[at:at + 3] == b"\xa9\x0b\x00"
        lines.append(f"org ${0xC00000 | at:06X} : db $A9,$0F,$00    ; lda #$000F: 8 + 8 words")
    for a in range(0, len(data), 16):
        if data[a:a + 16] != orig[a:a + 16]:
            lines.append(f"org ${0xC30000 + a:06X} : db " + ",".join(f"${b:02X}" for b in data[a:a + 16]))
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "gfxmjresult.bin").write_bytes(packed)
    (ROOT / "asm" / "gen" / "mjresult.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"mjresult: {npairs} letter pairs, {left} tiles left, font {len(packed)} bytes at ${DEST:06X}")


if __name__ == "__main__":
    main()
