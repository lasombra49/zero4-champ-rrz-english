"""ギャンブルの鬼 (Yasu's gambling adventure, Minigames mode): its own script and text engine, in English.

    python3 -X utf8 tools/gamble.py --extract   -> script/gamble/gamble.json (jp; keeps existing en)
    python3 -X utf8 tools/gamble.py             -> build/gamble.bin + asm/gen/gamble.asm (run by build.py)
    python3 -X utf8 tools/gamble.py --widths    line widths in px of the English (box: MAXW)

Engine ($C1:BEBA, docs/re/gamble.md): 50 scenes, word pointers at $CB:3E25 (bank $CB fixed: LDA #$00CB at
$C1:BEBC), scene = $0706, read offset $0708. Bytes 00-0F are control codes (jump table $C1:BEE4), 10 xx a 12x12
kanji from the minigame's own 191-glyph set ($7E:D000), anything else a 1-byte glyph from a copy of the dialogue
font $CF:EF10 at $7E:C000 (glyph = byte - 16, i.e. the dialogue font's code + 10). Text is drawn into a pixel
buffer at any x, so English uses the dialogue font's English glyphs (tools/mkfont.py) with the same codes as
tbl/en.tbl and the VWF advances of build/vwf_tables.asm:
  $C1:C473  SBC #$0005 -> SBC #$FFFB      glyph = byte - 6 (the dialogue font's own codes)
  $C1:C45C  x += 8      -> JSL adv        x += vwf_adv[byte]
  $C1:BEBC/$BEC6        script bank $CC, new pointer table (the script moves to free space in bank $CC)
  $C1:C060  LDA #$3AA5 : STA $00 -> JSL   picture handler (08): its table stays in bank $CB, so set $02 = $CB
  $C1:BD7A  load list $81:BB34 -> $BB35   skips $C9 table #$28, the engine's own punctuation glyphs written to
                                          $7E:CE00 (glyphs $E0-$EF), where the English font has lowercase a-p
Control codes in the JSON: {n} new line, {p} wait + clear, {c02} end of scene, {choice2} {choice3} (the lines
above are the options), {c05} / {c06} Yasu's talking animation on / off, {face:XX} {pic:XX} {c09:XX} .. {c0D:XX}
(one argument byte), {c0E} {c0F}. Real line breaks in the JSON strings are ignored.
"""
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from tbl import Table  # noqa: E402

ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
JSON = ROOT / "script" / "gamble" / "gamble.json"
TABLE, COUNT, BANK = 0x0B3E25, 50, 0x0B0000
DEST, DEST_END = 0xCCA000, 0xCCE700           # free after the near-table text (build.py packs it from $CC:06E7)
MAXW, LINES = 160, 3
KANJI = ("三香行貯金使込返帰醤油買何人謝近頃真保奴家燃放火世中悪建毎日酒飲仕事探景気付小学校上屋雀荘賭場所大変来暴"
         "奥旦那俺借耳確失慰料置服嬉待倍前風聞万内入陰応援嫌会台今一発予感師魂見全当腕鈍方済少貸話節介間違穴負言度街出"
         "病院用早治手術払代舞誰食支持険係員客困声元連後円責任者勝静高親回振泣様楽倒過労思題苦決心億稼遊暮別欲紙靖彦私"
         "以面目働分始許突立店伝太劇鬼相力知物足機九宝燈死本命嘘破壊最初")
ARG = {7: "face", 8: "pic", 9: "c09", 10: "c0A", 11: "c0B", 12: "c0C", 13: "c0D"}
NOARG = {0: "n", 1: "p", 2: "c02", 3: "choice2", 4: "choice3", 5: "c05", 6: "c06", 14: "c0E", 15: "c0F"}
CODE = {**{v: k for k, v in ARG.items()}, **{v: k for k, v in NOARG.items()}}
TOKEN = re.compile(r"\{(\w+)(?::([0-9A-Fa-f]{2}))?\}")


def pointers(rom):
    return [struct.unpack_from("<H", rom, TABLE + 2 * i)[0] for i in range(COUNT)]


def decode(rom, a, jp, stop=0x10000):
    """Scene text up to its end code (02 / 03 / 04) or the next scene's start (G38 falls through into G39)."""
    one = {k[0]: v for k, v in jp.dec.items() if len(k) == 1}
    one.update(zip(range(0xE6, 0xEC), "『』～…、。"))     # jp.tbl names these glyphs a-f (the English font's a-f)
    out = []
    while a < stop:
        c = rom[BANK + a]
        if c in ARG:
            out.append(f"{{{ARG[c]}:{rom[BANK + a + 1]:02X}}}"); a += 2
        elif c in NOARG:
            out.append(f"{{{NOARG[c]}}}" + ("\n" if c in (0, 1) else "")); a += 1
            if c in (2, 3, 4):
                return "".join(out), a
        elif c == 0x10:
            k = rom[BANK + a + 1]
            out.append(KANJI[k] if k < len(KANJI) else f"{{k{k:02X}}}"); a += 2
        else:
            out.append(one.get(c - 10, f"[{c:02X}]")); a += 1
    return "".join(out), a


def merge(tsv):
    """id<TAB>English lines (the scene's whole text on one line) into the JSON's en fields."""
    d = json.loads(JSON.read_text(encoding="utf-8"))
    by = {s["id"]: s for s in d["scenes"]}
    n = 0
    for line in Path(tsv).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        sid, _, en = line.partition("\t")
        by[sid]["en"] = en.replace("{n}", "{n}\n").replace("{p}", "{p}\n")
        n += 1
    JSON.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"gamble: merged {n} scenes")


def extract():
    rom = ROM.read_bytes()
    jp = Table.load(ROOT / "tbl" / "jp.tbl")
    old = {}
    if JSON.exists():
        old = {s["id"]: s for s in json.loads(JSON.read_text(encoding="utf-8"))["scenes"]}
    scenes = []
    ptrs = pointers(rom)
    for i, p in enumerate(ptrs):
        text, end = decode(rom, p, jp, min([q for q in ptrs if q > p] or [0x10000]))
        sid = f"G{i:02d}"
        scenes.append({"id": sid, "addr": f"CB{p:04X}", "bytes": end - p, "jp": text,
                       "en": old.get(sid, {}).get("en", ""), "notes": old.get(sid, {}).get("notes", "")})
    JSON.parent.mkdir(parents=True, exist_ok=True)
    JSON.write_text(json.dumps({"doc": __doc__.split("\n\n")[0], "scenes": scenes}, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(f"gamble: {len(scenes)} scenes -> {JSON.relative_to(ROOT)}")


def encode(text, en):
    out = bytearray()
    pos = 0
    text = text.replace("\n", "")
    for m in TOKEN.finditer(text):
        if m.start() > pos:
            out += en.encode(text[pos:m.start()])
        name, arg = m.group(1), m.group(2)
        if name not in CODE:
            out += en.encode(m.group(0))
        else:
            out.append(CODE[name])
            if name in ARG.values():
                out.append(int(arg, 16))
        pos = m.end()
    out += en.encode(text[pos:])
    return bytes(out)


def adv_table():
    t = (ROOT / "build" / "vwf_tables.asm").read_text().split("vwf_adv:")[1]
    return [int(x, 16) for x in re.findall(r"\$([0-9A-Fa-f]{2})", t)][:256]


def widths(scenes):
    import textfit
    bad = []
    for s in scenes:
        for page in re.split(r"\{p\}|\{c02\}|\{choice[23]\}", s["en"].replace("\n", "")):
            lines = page.split("{n}")
            if len(lines) > LINES:
                bad.append((s["id"], f"{len(lines)} lines", page))
            for ln in lines:
                w = textfit.width(TOKEN.sub("", ln))
                if w > MAXW:
                    bad.append((s["id"], f"{w}px", ln))
    return bad


def build():
    scenes = json.loads(JSON.read_text(encoding="utf-8"))["scenes"]
    lines = ["; generated by tools/gamble.py: ギャンブルの鬼 script in English (engine $C1:BEBA)", "hirom"]
    if not all(s["en"] for s in scenes):
        (ROOT / "asm" / "gen" / "gamble.asm").write_text("\n".join(lines) + "\n; not all scenes translated\n",
                                                          encoding="utf-8")
        print("gamble: untranslated scenes, original kept")
        return
    built = (ROOT / "build" / "zero4rrz_en.sfc").read_bytes()
    lo, hi = DEST & 0x3FFFFF, DEST_END & 0x3FFFFF
    assert set(built[lo:hi]) == {0xFF}, f"${DEST:06X}-${DEST_END:06X} is not free (near-table text grew?)"
    en = Table.load(ROOT / "tbl" / "en.tbl")
    adv = adv_table()
    code = bytearray()
    stub_adv = DEST
    # adv: x += vwf_adv[$04] (char code); 16-bit A/X/Y on entry; keeps X
    tab = DEST + 0x40
    code += bytes([0xDA, 0xAD, 0x0A, 0x07, 0x85, 0x00, 0xA6, 0x04, 0xBF, tab & 0xFF, tab >> 8 & 0xFF, tab >> 16,
                   0x29, 0xFF, 0x00, 0x18, 0x65, 0x00, 0x8D, 0x0A, 0x07, 0xFA, 0x6B])
    stub_pic = DEST + len(code)
    code += bytes([0xA9, 0xCB, 0x00, 0x85, 0x02, 0xA9, 0xA5, 0x3A, 0x85, 0x00, 0x6B])
    code += bytes(0x40 - len(code))
    code += bytes(adv[:256]) + bytes(256 - len(adv[:256]))
    ptab = DEST + len(code)
    code += bytes(2 * COUNT)
    for k, s in enumerate(scenes):
        a = DEST + len(code)
        struct.pack_into("<H", code, ptab - DEST + 2 * k, a & 0xFFFF)
        b = encode(s["en"], en)
        # scenes end with {c02} / {choice2} / {choice3}; the ending (G38) falls through into the next one as in
        # the original, so scenes stay in order
        assert b[-1] in (2, 3, 4) or (k + 1 < len(scenes) and s["jp"].rstrip()[-1] != "}" or
                                      s["jp"].rstrip().endswith("{c0A:09}")), f"{s['id']}: no end code"
        code += b
    assert DEST + len(code) <= DEST_END, "gamble script too long"
    (ROOT / "build" / "gamble.bin").write_bytes(code)
    lines += [f"org ${DEST:06X} : incbin \"../../build/gamble.bin\"",
              "org $C1BEBD : db $CC",
              f"org $C1BEC7 : dw ${ptab & 0xFFFF:04X}",
              "org $C1C474 : dw $FFFB",
              f"org $C1C45C : jsl ${stub_adv:06X} : nop #8",
              f"org $C1C060 : jsl ${stub_pic:06X} : nop",
              "org $C1BD7A : db $35"]       # load list $81:BB34 minus its first entry ($C9 table #$28: 『』～…、。
                                            # glyphs to $7E:CE00, over the English font's lowercase a-p)
    (ROOT / "asm" / "gen" / "gamble.asm").write_text("\n".join(lines) + "\n", encoding="utf-8")
    bad = widths(scenes)
    for b in bad:
        print("  gamble overflow:", *b)
    print(f"gamble: {len(code)} bytes at ${DEST:06X}" + (f", {len(bad)} overflows" if bad else ""))


if __name__ == "__main__":
    if "--extract" in sys.argv:
        extract()
    elif "--merge" in sys.argv:
        merge(sys.argv[sys.argv.index("--merge") + 1])
    elif "--widths" in sys.argv:
        for b in widths(json.loads(JSON.read_text(encoding="utf-8"))["scenes"]):
            print(*b)
    else:
        build()
