"""RR-Z scene warp: reach any story scene from a cold boot without playing (docs/re/events.md).

    python3 -X utf8 tools/debug/warp.py list [--grep SEGID]     scenes: name, chapter, label, first message
    python3 -X utf8 tools/debug/warp.py NAME [--rom R] [--frames N] [--mash N] [--out DIR] [--state-out F]
        NAME = ch00..ch18 (home screen of that chapter), a scene name (s_EF8E00 or a friendly name from
        tools/debug/names.json), or a message segment id (0E4910: the scene that shows it)
    python3 -X utf8 tools/debug/warp.py sweep [--jobs N] [--only a,b] [--rom R --tag T] [--script probe.lua]
        every scene -> work/qa/<T or warp>/<name>/sheet.png
    python3 -X utf8 tools/debug/warp.py regen [--rom R]             chapter home states -> work/states/chNN.mss

How: cold boot through title / new game / name entry (tools/routes/opening.txt); tools/debug/warp.lua sets the
story chapter ($B0:6426) and the "loaded game" flag at the first event-VM fetch of $EF:0000, so the game draws
that chapter's home screen; for a scene it then calls the scene's script label like the script's own gosub from
the first menu opcode, so the scene runs with its own picture and text and returns to the home menu.
Scenes = entry labels of the event scripts (tools/re/evdis.py: gosub / menu / switch targets); each runs with
the story flags of a fresh game, so flag-dependent branches inside it may differ from a playthrough (POKES).
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "re"))
from skill import SCRIPTS  # noqa: E402

EMU = [sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "emu.py")]
ORIG = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
NAMES = ROOT / "tools" / "debug" / "names.json"
LUA = ROOT / "tools" / "debug" / "warp.lua"
ROUTE = ROOT / "tools" / "routes" / "opening.txt"
ENV = dict(os.environ, MESEN=os.environ.get("MESEN", str(ROOT / "tools" / "mesen" / "Mesen")))
BOOT = 1600     # the route reaches $EF:0000 at about frame 1595


def table():
    """name -> dict(label, ch, msgs) for chapters and scenes."""
    import evdis
    w = evdis.w16
    out = {f"ch{k:02d}": {"label": None, "ch": k, "msgs": []} for k in range(19)}
    out.update({f"m{k:02d}": {"label": None, "ch": None, "mini": k, "msgs": []} for k in range(15)})
    sc = evdis.scenes()
    reach = {}
    for k in range(1, 19):
        _, _, labels, _ = evdis.walk([0xEF0000 | w(0xEF002C + 2 * k)])
        for t in labels:
            reach.setdefault(t, k)
    seg = segids()
    chroot = {0xEF0000 | w(0xEF002C + 2 * k): k for k in range(19)}
    for lab, ms in sc.items():
        ids = [seg.get(m, "?") for m in ms]
        if lab >> 16 == 0xE7:  # mini stories: the mode's own runner (warp.lua MINI)
            k = [w(0xD1F08C + 2 * i) for i in range(15)].index(lab & 0xFFFF) if (lab & 0xFFFF) in [
                w(0xD1F08C + 2 * i) for i in range(15)] else None
            if k is not None:
                out[f"m{k:02d}"]["msgs"] = ids
            continue
        if lab in chroot:     # a chapter's own script: the chapter warp runs it
            out[f"ch{chroot[lab]:02d}"]["msgs"] = ids
            continue
        out[f"s_{lab:06X}"] = {"label": lab, "ch": reach.get(lab, 1), "msgs": ids}
    names = json.loads(NAMES.read_text(encoding="utf-8")) if NAMES.exists() else {}
    for k, v in names.items():
        if k.startswith("_"):
            continue
        base = dict(out[v["scene"]]) if isinstance(v, dict) else dict(out[v])
        if isinstance(v, dict):
            base.update({kk: vv for kk, vv in v.items() if kk != "scene"})
        out[k] = base
    return out


def segids():
    m = {}
    for f in sorted((ROOT / "script").glob("*.json")):
        for s in json.loads(f.read_text(encoding="utf-8"))["segments"]:
            for i in s["idx"]:
                m[i] = s["id"]
    return m


def fine(segid, t):
    """Scene entry for a segment id at the nearest label of any kind (also branches on story flags) before
    the message opcode: reaches text inside flag-driven blocks; the picture may be the caller's."""
    import bisect
    import evdis
    idx = {v: k for k, v in segids().items()}
    want = {i for i, s in segids().items() if s == segid.upper()}
    _, msgs, labels, _ = evdis.walk(evdis.roots())
    labs = sorted(l for l in labels if l >> 16 == 0xEF)
    for a, mid in msgs:
        if mid in want and a >> 16 == 0xEF:
            ent = next(v for k, v in t.items() if k.startswith("s_") and segid.upper() in v["msgs"])
            e = evdis.entry_for(a)
            if e is not None:
                ent = dict(t.get(f"s_{e:06X}", ent), label=e)
            pk = evdis.pokes_for(ent["label"], a)
            if pk is not None:        # enter at the scene's own entry with the flags its branches need
                name = f"f_{segid.upper()}"
                t[name] = dict(ent, msgs=[segid.upper()],
                               pokes=",".join(f"0x{ad:06X}=0x{v:02X}/0x{mk:02X}" for ad, v, mk in pk))
                print("pokes:", t[name]["pokes"] or "(none)")
                return name
            lab = labs[bisect.bisect_right(labs, a) - 1]   # fallback: jump to the nearest label
            name = f"f_{lab:06X}"
            t[name] = {"label": lab, "ch": ent["ch"], "msgs": [segid.upper()]}
            return name
    sys.exit(f"{segid}: no message opcode found for it")


def resolve(name, t):
    if name in t:
        return name
    if "--fine" in sys.argv:
        return fine(name, t)
    for k, v in t.items():
        if k.startswith("s_") and name.upper() in v["msgs"]:
            return k
    sys.exit(f"unknown scene {name}: try `warp.py list`")


def run(name, t, rom=ORIG, frames=None, mash=40, out=None, state_out=None, extra=()):
    e = t[name]
    out = out or ROOT / "work" / "qa" / "warp" / name
    # a battery save left by an earlier run skips name entry, so the warp lands ~600 frames early and the boot
    # route's presses skip pages: always boot without one
    (ROOT / "tools" / "mesen" / "Saves" / (Path(rom).stem + ".srm")).unlink(missing_ok=True)
    if e.get("mini") is not None:
        cmd = EMU + [str(rom), "--out", str(out), "--route", str(ROOT / "tools" / "routes" / "ministory.txt"),
                     "--mash", str(mash), "--frames", str(frames or 4000), "--shot-every", "300", "--sheet",
                     "--script", str(LUA), "--var", f"MINI={e['mini']}"]
        if state_out:
            cmd += ["--state-out", str(state_out)]
        subprocess.run(cmd + list(extra), env=ENV, capture_output=True, text=True)
        log = Path(out) / "log.txt"
        return log.exists() and "warp: mini" in log.read_text(errors="replace"), out, []
    if not e["label"] and name.startswith("ch") and e["ch"] != 0:
        mash = 0      # mashing A on a chapter home picks menu items (one leads back to the title)
    cmd = EMU + [str(rom), "--out", str(out), "--route", str(ROUTE), "--mash", str(mash),
                 "--frames", str(frames or (BOOT + (3000 if e["label"] else 1400))), "--shot-every", "300",
                 "--sheet", "--script", str(LUA), "--var", f"CH={e['ch']}"]
    if e["label"] and e["ch"] == 18:   # chapter 18 is the ending: it runs its scenes without a menu
        e = dict(e, label=None)
    if e["label"]:
        cmd += ["--var", f"SCRIPT=0x{e['label']:06X}"]
    if e.get("pokes"):
        cmd += ["--var", f"POKES='{e['pokes']}'"]
    if state_out:
        cmd += ["--state-out", str(state_out)]
    cmd += list(extra)
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True)
    log = (Path(out) / "log.txt").read_text(encoding="utf-8", errors="replace") if (Path(out) / "log.txt").exists() else ""
    ok = "warp: chapter" in log and (not e["label"] or "warp: gosub" in log)
    return ok, out, r.stdout.strip().splitlines()[-1:] if r.stdout else []


def opt(args, k, default=None, conv=str):
    return conv(args[args.index(k) + 1]) if k in args else default


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    t = table()
    if a[0] == "list":
        g = opt(a, "--grep")
        for k, v in t.items():
            if g and g.upper() not in v["msgs"]:
                continue
            lab = f"{v['label']:06X}" if v["label"] else "-"
            where = f"ch{v['ch']:02d}" if v["ch"] is not None else "mini"
            print(f"{k:12s} {where} {lab} {len(v['msgs']):4d} msgs  {' '.join(v['msgs'][:3])}")
    elif a[0] == "sweep":
        only = opt(a, "--only")
        names = only.split(",") if only else [k for k in t if k.startswith(("ch", "m", "s_"))]
        rom = Path(opt(a, "--rom", str(ORIG)))
        base = ROOT / "work" / "qa" / opt(a, "--tag", "warp")
        extra = ["--script", opt(a, "--script")] if "--script" in a else []
        with ThreadPoolExecutor(opt(a, "--jobs", 6, int)) as ex:
            for n, (ok, out, _) in zip(names, ex.map(lambda n: run(n, t, rom=rom, out=base / n, extra=extra),
                                                     names)):
                print(f"{'ok ' if ok else 'NO '} {n}  {out}/sheet.png")
    elif a[0] == "regen":
        rom = Path(opt(a, "--rom", str(ORIG)))
        (ROOT / "work" / "states").mkdir(parents=True, exist_ok=True)
        for k in range(19):
            ok, out, _ = run(f"ch{k:02d}", t, rom=rom, frames=BOOT + 1400, mash=0,
                             state_out=ROOT / "work" / "states" / f"ch{k:02d}.mss")
            print(("ok " if ok else "NO ") + f"ch{k:02d}")
    else:
        n = resolve(a[0], t)
        ok, out, last = run(n, t, rom=Path(opt(a, "--rom", str(ORIG))), frames=opt(a, "--frames", None, int),
                            mash=opt(a, "--mash", 40, int), out=opt(a, "--out"), state_out=opt(a, "--state-out"))
        print(("ok " if ok else "NOT REACHED ") + f"{n} -> {out}/sheet.png", *last)
