"""Visual-QA tour: contact sheets of every screen we can reach, on the English build and on the original.
    python -X utf8 tools/tour.py [en|jp|both] [--only NAME[,NAME..]] [--jobs 4]

Writes work/qa/tour/<case>/sheet*.png (English, debug build) and work/qa/tour_jp/<case>/ (original + debug hook,
build/jp_debug.sfc), same case names, for tools/qa_gate (docs/visual-qa-brief.md). Run `python3 tools/debug/warp.py
regen` first (fresh debug ROM + work/states/hub.mss); the JP hub state is work/states/jp_hub.mss.
Cases: cold-boot routes (title, menus, name entry, opening, VS mode), every scene warp, finale sections via
tools/debug/entry.lua, shops with a car (tools/debug/poke.lua), the item screen, the RPG job, both minigames."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "debug"))
from skill import SCRIPTS  # noqa: E402

ROMS = {"en": (ROOT / "build" / "zero4rr_debug.sfc", ROOT / "work" / "states" / "hub.mss", "tour"),
        "jp": (ROOT / "build" / "jp_debug.sfc", ROOT / "work" / "states" / "jp_hub.mss", "tour_jp")}
ENV = dict(os.environ, MESEN=os.environ.get("MESEN", str(ROOT / "tools" / "mesen" / "Mesen")))
DBG = ROOT / "tools" / "debug"
SHOP_POKES = lambda t: ["--script", str(DBG / "poke.lua")] + sum(
    (["--var", f"A{i + 1}=0x{0x17F9 + i:04X}", "--var", f"V{i + 1}={t}"] for i in range(4)), []) + [
    "--var", "A5=0x17FD", "--var", "V5=1"]


def route_file(name):
    return [ln for ln in (ROOT / "tools" / "routes" / name).read_text().splitlines()
            if ln.strip() and not ln.startswith("#")]


def presses(*items):
    """'k' = 6-frame press, 'k*n' = n repeats with 40 idle frames, ints = idle frames."""
    out = []
    for it in items:
        if isinstance(it, int):
            out.append(f"{it} -")
        else:
            k, _, n = it.partition("*")
            for _ in range(int(n or 1)):
                out += [f"6 {k}", "40 -"]
    return ";".join(out)


def cases():
    import warp
    stubs = warp.scenes()
    out = []
    # cold boot (no state)
    out.append(dict(name="boot_menus", boot=True, route=";".join(route_file("boot.txt")), frames=2400, every=30))
    out.append(dict(name="name_entry_opening", boot=True, route=";".join(route_file("name_ken.txt")), frames=15500,
                    mash=40, every=60))
    rc = (ROOT / "work" / "play" / "rc" / "log.tsv")
    vs = [ln.split("\t")[2] for ln in rc.read_text().splitlines() if ln.count("\t") >= 2] if rc.exists() else []
    if vs:
        out.append(dict(name="vs_mode", boot=True, route=";".join(vs), frames=8000, every=45))
    rk = (ROOT / "work" / "play" / "rk" / "log.tsv")   # VS RANKING pages (banners, tools/rankbanner.py)
    if rk.exists():
        out.append(dict(name="vs_ranking", boot=True, frames=3500, every=53,
                        route=";".join(ln.split("\t")[2] for ln in rk.read_text().splitlines() if ln.count("\t") >= 2)))
    # scene warps from the hub
    names = json.loads((DBG / "scenes.json").read_text(encoding="utf-8"))
    for n in names:
        if not n.startswith("_"):
            out.append(dict(name=f"scene_{n}", stub=stubs[n], frames=6000, mash=45, every=45))
    fin = stubs["finale"]
    for n, script, frames in (("finale_rounds", 0x02BE52, 8000), ("ending_win_credits", 0x02C113, 15000),
                              ("ending_loss", 0x02C1DC, 5000)):
        out.append(dict(name=n, stub=fin, frames=frames, mash=45, every=45,
                        extra=["--script", str(DBG / "entry.lua"), "--var", f"SCRIPT=0x{script:06X}"]))
    ps = stubs["pro_street"]
    entry = ["--script", str(DBG / "entry.lua"), "--var", "SCRIPT=0x03AD78"]
    out.append(dict(name="shop_parts", stub=ps, frames=2650 + 3800, every=30, extra=entry + SHOP_POKES(3),
                    route=presses(2650, "a", 150, "a", 250, "right*12", "down", "left*6", "a", 300, "a", 300,
                                  "right", "a", 300, "a", 300)))
    out.append(dict(name="shop_tune", stub=ps, frames=2650 + 2500, every=30, extra=entry + SHOP_POKES(2),
                    route=presses(2650, "a", 200, "a", 250, "a", 250, "down*5", "a", 300, "a", 300)))
    out.append(dict(name="shop_buy_car", stub=ps, frames=2650 + 2500, every=30, extra=entry + SHOP_POKES(0),
                    route=presses(2650, "a", 200, "a", 250, "right*4", "a", 300, "a", 300)))
    out.append(dict(name="item_screen", stub=None, frames=1500, every=30,
                    extra=["--script", str(DBG / "items.lua")], route=presses(200, "down*20")))
    rpg = ["--script", str(DBG / "flags.lua"), "--var", "SET=0x28", "--script", str(DBG / "party.lua"),
           "--var", "MP=1"]
    # phase 1 (pre): the job intro with A-mash, saved at frame 3700 (docs/re/debug.md); phase 2: the party pick,
    # the Kowloon field (walk until an encounter), the field menu, then A-mash through the battle
    out.append(dict(name="rpg_kowloon", stub=stubs["security_job"], frames=3700, mash=45, every=45, extra=rpg,
                    pre=True))
    out.append(dict(name="rpg_kowloon_2", from_pre="rpg_kowloon", frames=7000, mash=45, every=45, extra=rpg[2:],
                    route=";".join(route_file("kowloon_pick.txt")) + ";" +
                          presses("down*8", "up*8", "down*8", "up*8", "l", 200, "a", 200, "b", "b")))
    out.append(dict(name="tank_attract", stub=0x01F758, frames=2700, every=30))
    out.append(dict(name="tank_play", stub=0x01F758, frames=4000, mash=45, every=45))
    out.append(dict(name="roach_info", stub=0x01F733, frames=1500, every=30,
                    route=presses(300, "down", 20, "a", 360, "a", 260, "a", 260)))
    out.append(dict(name="roach_play", stub=0x01F733, frames=1800, every=30,
                    route=presses(300, "a", 160, "r", "a", 160, "a", 120, "x", 120, "y", 300)))
    return out


def run(case, which):
    rom, hub, sub = ROMS[which]
    out = ROOT / "work" / "qa" / sub / case["name"]
    args = [sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "emu.py"), str(rom), "--out", str(out),
            "--frames", str(case["frames"]), "--shot-every", str(case["every"]), "--sheet", "--timeout", "1500"]
    if case.get("mash"):
        args += ["--mash", str(case["mash"])]
    if case.get("pre"):
        args += ["--state-out", str(out / "end.mss")]
    if case.get("boot"):   # empty battery save: Mesen keeps the last run's .srm, which skipped name entry
        blank = ROOT / "work" / "qa" / "blank.srm"
        if not blank.exists():
            blank.write_bytes(bytes(8192))
        args += ["--sav", str(blank)]
    if case.get("from_pre"):
        args += ["--state-in", str(out.parent / case["from_pre"] / "end.mss")]
    elif not case.get("boot"):
        args += ["--state-in", str(hub)]
        if case.get("stub") is not None:
            args += ["--script", str(DBG / "warp.lua"), "--var", f"STUB=0x{case['stub']:06X}"]
    args += case.get("extra", [])
    if case.get("route"):
        args += ["--route-str", case["route"]]
    r = subprocess.run(args, env=ENV, cwd=ROOT, capture_output=True, text=True)
    sheets = len(list(out.glob("*sheet*.png")))
    return f"{which} {case['name']}: exit {r.returncode}, {sheets} sheets"


def main(a):
    which = [w for w in a if w in ("en", "jp", "both")] or ["both"]
    which = ["en", "jp"] if which[0] == "both" else which
    only = a[a.index("--only") + 1].split(",") if "--only" in a else None
    jobs = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 4
    todo = [(c, w) for w in which for c in cases() if not only or c["name"] in only]
    first = [cw for cw in todo if not cw[0].get("from_pre")]
    later = [cw for cw in todo if cw[0].get("from_pre")]     # need their pre case's saved state
    with ThreadPoolExecutor(jobs) as ex:
        for batch in (first, later):
            for line in ex.map(lambda cw: run(*cw), batch):
                print(line, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
