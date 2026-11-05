"""Scene warp (debug build). Reach any scene from the hub without playing.

    python tools/debug/warp.py regen                 build the debug ROM + the hub savestate (after any rebuild)
    python tools/debug/warp.py list                  scene names
    python tools/debug/warp.py SCENE [--frames N] [--mash N] [--out DIR] [--route R]
        SCENE = a name from tools/debug/scenes.json or a script table id (e.g. 00AAA5)

How: build.py --debug adds asm/debug.asm; tools/debug/warp.lua sets the warp request; the scene stub (code that
sets the scene's tables and starts its event VM session, found by tools/inventory.py) runs as a nested call
from the hub room, then the game returns to the room. The hub state is made from a cold boot (route
tools/routes/name_ken.txt, name "Ken", then mash A into the room) and must be regenerated after every build:
savestates carry old code."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

EMU = [sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "emu.py")]
DEBUG_ROM = ROOT / "build" / "zero4rr_debug.sfc"
HUB = ROOT / "work" / "states" / "hub.mss"
SCENES = ROOT / "tools" / "debug" / "scenes.json"
ENV = dict(os.environ, MESEN=os.environ.get("MESEN", str(ROOT / "tools" / "mesen" / "Mesen")))


def scenes():
    """name -> stub, from the scene tables' setup code (first stub per table) plus names in scenes.json."""
    import inventory
    tables, _, _ = inventory.build()
    out = {}
    for t in tables:
        if t["kind"] == "scene":
            for i, r in enumerate(t["src"]):
                o = r["at"]
                out[f"{t['table']:06X}" + (f".{i}" if i else "")] = ((o >> 15) << 16) | 0x8000 | (o & 0x7FFF)
    names = json.loads(SCENES.read_text(encoding="utf-8")) if SCENES.exists() else {}
    for name, tab in names.items():
        if not name.startswith("_"):
            out[name] = out[tab]
    return out


def run(args, **kw):
    print(" ".join(map(str, args[3:])))
    return subprocess.run(args, env=ENV, cwd=ROOT, **kw).returncode


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if a[0] == "regen":
        if subprocess.run([sys.executable, "-X", "utf8", "build.py", "--debug"], cwd=ROOT).returncode:
            return 1
        HUB.parent.mkdir(parents=True, exist_ok=True)
        rc = run(EMU + [str(DEBUG_ROM), "--out", str(ROOT / "work" / "qa" / "hub"), "--route",
                        str(ROOT / "tools" / "routes" / "name_ken.txt"), "--mash", "40", "--frames", "15500",
                        "--shots", "15490", "--state-out", str(HUB), "--timeout", "600"])
        print(f"hub state: {HUB} (check work/qa/hub/f015490.png shows the room)")
        return rc
    sc = scenes()
    if a[0] == "list":
        for k, v in sc.items():
            print(f"{k:12} ${v:06X}")
        return 0
    name = a[0]
    if name not in sc:
        sys.exit(f"unknown scene {name}; try: python tools/debug/warp.py list")
    opt = {"--frames": "3000", "--mash": "45", "--out": str(ROOT / "work" / "qa" / f"warp_{name}")}
    rest = list(a[1:])
    for k in list(opt):
        if k in rest:
            i = rest.index(k)
            opt[k] = rest[i + 1]
            del rest[i:i + 2]
    if not HUB.exists():
        sys.exit("no hub state: run python tools/debug/warp.py regen")
    return run(EMU + [str(DEBUG_ROM), "--out", opt["--out"], "--state-in", str(HUB), "--script",
                      str(ROOT / "tools" / "debug" / "warp.lua"), "--var", f"STUB=0x{sc[name]:06X}",
                      "--frames", opt["--frames"], "--mash", opt["--mash"], "--shot-every", "60", "--sheet",
                      "--timeout", "600"] + rest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
