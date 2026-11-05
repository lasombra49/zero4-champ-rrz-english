"""Build Zero4 Champ RR (English). Checks the dump against rom.sha1 first.

    python build.py                    -> build/zero4rr_en.sfc   (en text where present, else jp; VWF engine)
    python build.py --identity         -> build/identity.sfc     (jp re-encoded in place: must equal the original)
    python build.py --reloc-jp         -> build/reloc_jp.sfc     (jp text, tables relocated, no engine patch)
    python build.py --marker           -> build/marker.sfc       (every segment replaced by its id marker)

Relocation: every message table (pointer list, plus group table for scenes, plus its strings) moves as one unit
into the expanded banks $40-$5F (file 0x200000-0x2FFFFF); each code/event reference in the table's `src` gets the
new address. Writes build/writes.json (every range written) for romdiff.py."""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import inventory  # noqa: E402
import textfit  # noqa: E402
from tbl import Table  # noqa: E402

ORIG = ROOT / "rom" / "Zero 4 Champ RR (Japan) (Rev 1).sfc"
SIZE = 0x300000           # 3 MB
FREE_START = 0x200000      # bank $40
CODE_START = 0x2F8000      # bank $5F: engine code and data (asm/main.asm); text stays below
SEGMAP = {}                # segment id -> [file offset, length] in the built ROM (build/segs.json, tools/overflow.py)
ASAR = ROOT / "tools" / "asar" / "asar"


class Bank:
    """Bump allocator over 32 KB LoROM banks starting at FREE_START; a unit never crosses a bank."""

    def __init__(self, start=FREE_START, end=SIZE):
        self.pos, self.end = start, end

    def alloc(self, n):
        if n > 0x8000:
            raise ValueError(f"unit of {n} bytes exceeds a bank")
        if (self.pos & 0x7FFF) + n > 0x8000:
            self.pos = (self.pos | 0x7FFF) + 1
        if self.pos + n > self.end:
            raise ValueError("out of expanded space")
        p = self.pos
        self.pos += n
        return p


def cpu(o):
    """file offset -> (bank, 16-bit addr), LoROM"""
    return o >> 15, 0x8000 | (o & 0x7FFF)


def load_script():
    segs = {}
    for f in sorted((ROOT / "script").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        prof, _ = textfit.profile(d["table"], d["kind"], d["segments"])
        for s in d["segments"]:
            s["_prof"] = prof
            segs[int(s["id"], 16)] = s
    return segs


def text_for(s, mode):
    if mode == "marker":
        return marker(s)
    if mode in ("jp", "identity") or not s.get("en"):
        return s["jp"]
    text, probs = textfit.fit_segment(s, s["_prof"])
    if probs:
        print(f"warning {s['id']}: " + "; ".join(probs))
    return text


def marker(s):
    """Id marker that keeps the segment's control structure: the id (hex digits draw with the English font), the
    original splice codes in order (callbacks may consume state per call), then the original terminator."""
    jp = s["jp"]
    tail = ""
    for t in ("{eom}", "{end}", "{br}"):
        if jp.endswith(t):
            tail = t
            break
    ctrl = "".join(re.findall(r"\{c0[567]\}", jp))
    return f"{s['id']}{ctrl}{tail}"


def build(mode):
    check_rom.check()
    rom = bytearray(ORIG.read_bytes())
    segs = load_script()
    jp = Table.load(ROOT / "tbl" / "jp.tbl")
    en = Table.load(ROOT / "tbl" / "en.tbl") if (ROOT / "tbl" / "en.tbl").exists() else jp
    writes = []

    def put(off, data, why):
        rom[off:off + len(data)] = data
        writes.append([off, len(data), why])

    if mode == "identity":
        for o, s in segs.items():
            put(o, jp.encode(s["jp"]), s["id"])
        return rom, writes

    rom += bytes([0xFF]) * (SIZE - len(rom))
    rom[0x7FD7] = 0x0C
    alloc = Bank(end=CODE_START)
    tables, _, _ = inventory.build()
    codec = jp if mode in ("jp",) else en
    newtab = {}
    for t in tables:
        bank_base = t["table"] & ~0x7FFF
        targets = []  # segment starts used by this table, in original order
        for _, p in t["ptrs"]:
            o = bank_base | (p & 0x7FFF)
            if o not in targets:
                targets.append(o)
        order = sorted(targets)
        # include continuation segments? segments are keyed by pointer target, so each target is one segment
        blobs = []
        for o in order:
            s = segs[o]
            txt = text_for(s, mode)
            try:
                b = codec.encode(txt)
            except ValueError as e:
                raise SystemExit(f"{s['id']}: {e}")
            blobs.append(b)
        head = 2 * len(t.get("groups", [])) + 2 * len(t["ptrs"])
        total = head + sum(map(len, blobs))
        base = alloc.alloc(total)
        newbank, _ = cpu(base)
        # strings
        pos = base + head
        newaddr = {}
        for o, b in zip(order, blobs):
            newaddr[o] = pos
            SEGMAP[segs[o]["id"]] = [pos, len(b)]
            pos += len(b)
        data = bytearray()
        list_base = base + 2 * len(t.get("groups", []))
        if t["kind"] == "scene":
            old_list = t["list"]
            for _, g in t["groups"]:
                old_sub = bank_base | (g & 0x7FFF)
                data += cpu(list_base + (old_sub - old_list))[1].to_bytes(2, "little")
        for _, p in t["ptrs"]:
            data += cpu(newaddr[bank_base | (p & 0x7FFF)])[1].to_bytes(2, "little")
        for b in blobs:
            data += b
        put(base, bytes(data), f"table {t['table']:06X}")
        newtab[t["table"]] = ((newbank << 16) | cpu(base)[1], (newbank << 16) | cpu(base + total)[1])
        # references
        top = base
        _, a16 = cpu(top)
        for r in t["src"]:
            put(r["lo"], bytes([a16 & 0xFF]), f"ref {r['at']:06X}")
            put(r["hi"], bytes([a16 >> 8]), f"ref {r['at']:06X}")
            put(r["bank"], bytes([newbank]), f"ref {r['at']:06X}")
            if "lo2" in r:
                a2 = a16 + 1
                put(r["lo2"], bytes([a2 & 0xFF]), f"ref {r['at']:06X}")
                put(r["hi2"], bytes([a2 >> 8]), f"ref {r['at']:06X}")
                put(r["bank2"], bytes([newbank]), f"ref {r['at']:06X}")
                put(r["bank3"], bytes([newbank]), f"ref {r['at']:06X}")
    # relocated table addresses for the engine (asm/main.asm: fixed 12 px cells on the name-entry keyboard)
    (ROOT / "asm" / "gen" / "reloc.asm").write_text(
        "; generated by build.py: CPU address of each relocated message table (!T_) and the end of its block (!E_)\n"
        + "".join(f"!T_{k:06X} = ${a:06X}\n!E_{k:06X} = ${e:06X}\n" for k, (a, e) in sorted(newtab.items())),
        encoding="utf-8")
    return rom, writes


def main():
    mode = "en"
    for flag, m in (("--identity", "identity"), ("--reloc-jp", "jp"), ("--marker", "marker")):
        if flag in sys.argv:
            mode = m
    if mode in ("en", "marker"):
        # generated from the ROM's own data, so not committed (asm/gen/font.asm, hud.asm, rpg.asm; widths*.bin)
        import contextlib
        import io
        import hudfont
        import kbdglyphs
        import mkfont
        import rpgui
        import carpanel
        import credits
        import rankbanner
        import roachgfx
        import roachinfo
        import roachlogo
        import setupicons
        import shopicons
        import shortarts
        import tankhelp
        import tanklogo
        import vsmenu
        import vspoints
        import vsrank
        with contextlib.redirect_stdout(io.StringIO()):
            mkfont.main()      # font.asm, widths*.bin, tbl/en.tbl (read by build() below)
            hudfont.main()     # hud.asm, hud_months.asm
            kbdglyphs.main()   # kbd.asm
            vspoints.main()    # vspoints.asm (VS tuning-points screen)
            vsmenu.main()      # vsmenu.asm (VS menu field widths)
            vsrank.main()      # vsrank.asm (VS ranking default names)
            rankbanner.main()  # rankbanner.asm (VS ranking banners)
            carpanel.main()    # carpanel.asm (car spec panel 円 -> YEN)
            shortarts.main()   # shortarts.asm (RPG Arts popup short names)
            credits.main()     # credits.asm (staff credits after the win ending)
            shopicons.main()   # shopicons.asm (story shop icons BUY / SELL / TUNE / PARTS)
            tankhelp.main()    # tankhelp.asm (Tank Battle help screens)
            tanklogo.main()    # tanklogo.asm (Tank Battle title logo, power-up icons)
            roachinfo.main()   # roachinfo.asm (Roach Panic INFORMATION pages, clear message)
            roachgfx.main()    # roachgfx.asm (Roach Panic HUD words, Is this OK? / YES NO)
            roachlogo.main()   # roachlogo.asm (Roach Panic title ROACH)
            setupicons.main()  # setupicons.asm (race setup icon labels, driving-school pedals)
        rpgui.build_asm()      # rpg.asm
    rom, writes = build(mode)
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    name = {"identity": "identity.sfc", "jp": "reloc_jp.sfc", "marker": "marker.sfc", "en": "zero4rr_en.sfc"}[mode]
    path = out / name
    path.write_bytes(rom)
    if mode in ("en", "marker") and (ROOT / "asm" / "main.asm").exists():
        r = subprocess.run([str(ASAR), "--fix-checksum=off", str(ROOT / "asm" / "main.asm"), str(path)])
        if r.returncode:
            raise SystemExit("asar failed")
    (out / "writes.json").write_text(json.dumps(writes))
    (out / "segs.json").write_text(json.dumps(SEGMAP))
    print(f"{path} ({len(rom)} bytes, {len(writes)} writes)")
    if mode == "en" and "--debug" in sys.argv:  # debug build: release ROM + asm/debug.asm (scene warp)
        dbg = out / "zero4rr_debug.sfc"
        dbg.write_bytes(path.read_bytes())
        r = subprocess.run([str(ASAR), "--fix-checksum=off", str(ROOT / "asm" / "debug.asm"), str(dbg)])
        if r.returncode:
            raise SystemExit("asar failed (debug.asm)")
        print(f"{dbg} (debug build: scene warp, never release)")


if __name__ == "__main__":
    main()
