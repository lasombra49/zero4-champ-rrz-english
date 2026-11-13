"""Build Zero4 Champ RR-Z (English). Checks the dump against rom.sha1 first.

    python3 -X utf8 build.py --identity   -> build/identity.sfc  (jp re-encoded in place, table rewritten:
                                                                     must equal the original byte for byte)
    python3 -X utf8 build.py --reloc-jp   -> build/reloc_jp.sfc  (jp text moved to the expansion banks $F0-$FF,
                                                                     old regions filled with $FF: proves the table
                                                                     is the only way to the text)
    python3 -X utf8 build.py --marker     -> build/marker.sfc    (every segment = its id + its splice and
                                                                     trailing control codes; relocated)
    python3 -X utf8 build.py              -> build/zero4rrz_en.sfc (en where present, else jp; relocated)

Text: one global table $CF:4A41 of 4510 24-bit pointers (docs/re/text.md). A segment runs from a pointer
target to its {end} or the next target; segments that fall through into the next one (93) move with it as one
unit. A unit never crosses a 64 KB bank (the text VM keeps the bank fixed). The ROM grows from 3 MB to 4 MB
(the header already says 4 MB, map $31 HiROM). Writes build/writes.json (ranges written) for romdiff.py.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import inventory  # noqa: E402

ORIG = inventory.ROM_PATH
TABLE, COUNT = inventory.TABLE, inventory.COUNT
FREE_START, FREE_END = 0x300000, 0x380000      # banks $F0-$F7 text; $F8-$FE graphics; $FF:E000 module text; $FF:F000+ engine
ASAR = ROOT / "tools" / "asar" / "asar"
ENGINE = ["gen/font.asm", "vwf.asm", "gen/modtext.asm", "gen/filesel.asm",   # marker + English (tools/mkfont,
          "gen/keyboard.asm", "gen/racecard.asm", "gen/credits.asm",          # modtext, filesel, keyboard,
          "gen/stealth.asm", "gen/tunescreen.asm", "gen/specscreen.asm",       # racecard, credits, stealth,
          "gen/scenepics.asm", "gen/vsmenu.asm", "gen/vsplates.asm",
          "gen/vsrank.asm", "gen/cardmode.asm", "gen/mjrules.asm",
          "gen/pachinko.asm", "gen/luminous.asm", "gen/mjresult.asm",
          "gen/mjcalls.asm", "gen/mjpanel.asm", "gen/mjdraw.asm",
          "gen/rpgnames.asm", "gen/mjbanner.asm", "gen/gamble.asm",
          "gen/gamblegfx.asm", "gen/mgmenus.asm", "gen/mjtitle.asm",
          "gen/mjlogo.asm", "gen/mgcards.asm", "gen/pachfront.asm",
          "gen/gamblepics.asm", "gen/pachhall.asm"]
                                                                                # tunescreen .py)
_EN = []


def en_table():
    """tbl/en.tbl (jp.tbl + the English VWF font's ASCII), regenerated with the font by tools/mkfont.py."""
    if not _EN:
        import subprocess
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "mkfont.py")], check=True,
                       capture_output=True)
        from tbl import Table
        _EN.append(Table.load(ROOT / "tbl" / "en.tbl"))
    return _EN[0]
OUT = ROOT / "build"


def load_script():
    segs = {}
    for f in sorted((ROOT / "script").glob("*.json")):
        for s in json.loads(f.read_text(encoding="utf-8"))["segments"]:
            segs[s["id"]] = s
    return segs


def units(segs):
    """Group the inventory's segments into units: runs joined by fall-through (no {end} before the next start)."""
    out, cur = [], []
    for i, s in enumerate(segs):
        cur.append(s)
        full = s["start"] + inventory.JP.decode(inventory.ROM, s["start"], maxlen=4000)[1]
        nxt = segs[i + 1]["start"] if i + 1 < len(segs) else None
        if not (nxt is not None and full > nxt and s["end"] == nxt):
            out.append(cur); cur = []
    return out


SPLICE = re.compile(r"\{(?:hero|num|num32|snum|sub58|subtab)\}")
TAIL = re.compile(r"(?:\{[a-z0-9]+\})+$")


def marker(s):
    """Segment id (drawn with the game's own digit / capital glyphs), the segment's splice codes in order (their
    handlers may consume state), then its trailing control codes (page / wait / end, or none for a fall-through)."""
    jp = s["jp"]
    tail = TAIL.search(jp)
    tail = tail.group(0) if tail else ""
    ctrl = "".join(SPLICE.findall(jp[:len(jp) - len(tail)]))
    return f"{s['id']}{ctrl}{tail}"


def put_table(rom, k, off, at=None):
    a = 0xC00000 | off
    i = TABLE + 3 * k if at is None else at
    rom[i:i + 3] = bytes([a & 0xFF, (a >> 8) & 0xFF, a >> 16])


def put_extra(rom, newpos, writes):
    """Rewrite the other pointer tables (inventory.EXTRA) with the segments' new places."""
    for at, target in inventory.extra_entries():
        put_table(rom, None, newpos[target], at=at)
        writes.append([at, at + 3])


def put_near(rom, newpos, writes):
    """Rewrite the bank-$CC 16-bit pointer table (inventory.NEAR); its targets were packed into bank $CC."""
    for at, target in inventory.near_entries():
        p = newpos[target]
        assert p >> 16 == 0x0C, f"near target {target:06X} placed outside bank $CC ({p:06X})"
        rom[at:at + 2] = (p & 0xFFFF).to_bytes(2, "little")
    base, n = inventory.NEAR
    writes.append([base, base + 2 * n])


def checksum(rom):
    rom[0xFFDC:0xFFE0] = b"\xff\xff\x00\x00"
    s = sum(rom[:0x400000 if len(rom) > 0x300000 else len(rom)]) & 0xFFFF
    rom[0xFFDC:0xFFDE] = (s ^ 0xFFFF).to_bytes(2, "little")
    rom[0xFFDE:0xFFE0] = s.to_bytes(2, "little")


def build(mode):
    check_rom.main() if hasattr(check_rom, "main") else None
    orig = ORIG.read_bytes()
    entries, segs = inventory.build()
    script = load_script()
    a = sys.argv
    for i, x in enumerate(a):          # --try ID=English text  (spike lines, English build only)
        if x == "--try" and i + 1 < len(a):
            sid, _, txt = a[i + 1].partition("=")
            script[sid] = dict(script[sid], en=txt)
    writes = []
    if mode == "identity":
        rom = bytearray(orig)
        newpos = {}
        for start, end in inventory.regions(segs):
            p = start
            for s in segs:
                if start <= s["start"] < end:
                    b = inventory.JP.encode(script[f"{s['start']:06X}"]["jp"])
                    newpos[s["start"]] = p
                    rom[p:p + len(b)] = b
                    p += len(b)
            assert p <= end, f"region {start:06X} overflows"
            writes.append([start, p])
        for k, e in enumerate(entries):
            if e is not None:
                put_table(rom, k, newpos[e])
        writes.append([TABLE, TABLE + 3 * COUNT])
        put_extra(rom, newpos, writes)
        put_near(rom, newpos, writes)
        name = "identity.sfc"
    else:
        text_of = {"reloc-jp": lambda s: s["jp"], "marker": marker}.get(mode, lambda s: s["en"] or s["jp"])
        rom = bytearray(orig) + bytearray(b"\xff" * (0x400000 - len(orig)))
        for start, end in inventory.regions(segs):
            rom[start:end] = b"\xff" * (end - start)
            writes.append([start, end])
        pos, newpos = FREE_START, {}
        near = {t for _, t in inventory.near_entries()}
        ncc, cc_end = inventory.NEAR_SPACE
        for u in units(segs):
            if all(s["orphan"] for s in u):
                continue                      # no pointer reaches it: dropped with its old region
            blob = []
            for s in u:
                seg = script[f"{s['start']:06X}"]
                if mode == "en" and seg["en"]:
                    import textfit            # wrap authored English to the segment's box (tools/boxes.json)
                    blob.append((s, en_table().encode(textfit.wrap(f"{s['start']:06X}", seg["en"]))))
                else:
                    blob.append((s, inventory.JP.encode(text_of(seg))))
            n = sum(len(b) for _, b in blob)
            if any(s["start"] in near for s in u):      # 16-bit pointers reach it: stays in bank $CC
                if ncc + n > cc_end:
                    sys.exit("bank $CC full (near-table text)")
                for s, b in blob:
                    newpos[s["start"]] = ncc
                    rom[ncc:ncc + len(b)] = b
                    ncc += len(b)
                continue
            if (pos & 0xFFFF) + n > 0x10000:
                pos = (pos | 0xFFFF) + 1
            if pos + n > FREE_END:
                sys.exit("out of expansion space")
            for s, b in blob:
                newpos[s["start"]] = pos
                rom[pos:pos + len(b)] = b
                pos += len(b)
        writes.append([FREE_START, pos])
        (OUT).mkdir(exist_ok=True)
        (OUT / "segs.json").write_text(json.dumps({f"{0xC00000 | p:06X}": f"{s:06X}" for s, p in newpos.items()}))
        for k, e in enumerate(entries):
            if e is not None:
                put_table(rom, k, newpos[e])
        writes.append([TABLE, TABLE + 3 * COUNT])
        put_extra(rom, newpos, writes)
        put_near(rom, newpos, writes)
        checksum(rom)
        writes.append([0xFFDC, 0xFFE0])
        name = {"reloc-jp": "reloc_jp.sfc", "marker": "marker.sfc"}.get(mode, "zero4rrz_en.sfc")
        print(f"text: {pos - FREE_START} bytes in $F0-$FF ({(FREE_END - pos) // 1024} KB left)")
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_bytes(rom)
    if mode in ("marker", "en") and "--no-engine" not in sys.argv:
        en_table()                            # (re)generates asm/gen/font.asm and build/vwf_tables.asm
        import subprocess
        for tool in ("modtext.py", "filesel.py", "keyboard.py", "racecard.py", "credits.py", "stealth.py",
                     "tunescreen.py", "specscreen.py", "scenepics.py", "vsmenu.py",
                     "vsplates.py", "vsrank.py", "cardmode.py", "mjrules.py", "pachinko.py", "luminous.py", "mjresult.py", "mjcalls.py", "mjpanel.py", "mjdraw.py", "rpgnames.py", "mjbanner.py", "gamble.py", "gamblegfx.py", "mgmenus.py", "mjtitle.py", "mjlogo.py", "mgcards.py", "pachfront.py", "gamblepics.py", "pachhall.py"):
            subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / tool)], check=True)
        for f in ENGINE:
            r = subprocess.run([str(ASAR), "--fix-checksum=on", str(ROOT / "asm" / f), str(OUT / name)],
                               capture_output=True, text=True)
            if r.returncode:
                sys.exit(f"asar {f}: {r.stdout}{r.stderr}")
        writes += [[0xD07014 & 0x3FFFFF, 0x107019], [0x107031, 0x10703A], [0x380000, 0x400000],
                   [0x02DABA, 0x02DACF], [0x02DF28, 0x02DF41]]
    (OUT / "writes.json").write_text(json.dumps([[f"{a:06X}", f"{b:06X}"] for a, b in writes]))
    if mode == "identity":
        same = bytes(rom) == orig
        print(f"identity: {'byte-identical' if same else 'DIFFERS'} ({OUT / name})")
        return 0 if same else 1
    print(f"wrote {OUT / name}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(build("identity" if "--identity" in a else "reloc-jp" if "--reloc-jp" in a
                   else "marker" if "--marker" in a else "en"))
