"""Release package: build, check everything, make the BPS patch and zip it with a README (never publishes).

    python -X utf8 tools/release.py --version 1.0 [--force] [--test]

Stops at the first failure:
  1. build.py (release build, no debug tool)            5. qa_gate.py check (visual QA verdicts for every sheet)
  2. tools/check.py (roundtrip + lint)                  6. debug hook absent from the release ROM
  3. smoke boot in Mesen (tools/routes/boot.txt)        7. SNES checksum fixed on a copy, BPS made, re-applied
  4. no Japanese inside any inserted string                to a clean original and compared byte for byte
     (jp_left.py over the text banks, runs inside       8. README.txt with the base / patched hashes, zip
     build/segs.json spans)
Output: release/v<version>/ (gitignored): Zero4ChampRR_EN_v<version>.bps, README.txt, the zip; the playable
patched image goes to build/zero4rr_en_v<version>.sfc. An existing version's folder is never overwritten without
--force. --test skips step 5 and names everything ..._test (for sharing a test patch, not a release).
Publishing (GitHub release, upload) is the user's call, not this script's."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
ORIG = ROOT / "rom" / "Zero 4 Champ RR (Japan) (Rev 1).sfc"
BUILT = ROOT / "build" / "zero4rr_en.sfc"
TEXT_BANKS = "200000-2F7FFF"          # relocated script tables (build.py FREE_START..CODE_START)
DEBUG_SITE = (0x000D4B, 6)            # $00:8D4B, the opcode fetch asm/debug.asm hooks
EMULATOR = "Mesen 2.2.1"


def step(name):
    print(f"== {name}", flush=True)


def fail(msg):
    sys.exit(f"release stopped: {msg}")


def run(args, **kw):
    r = subprocess.run(args, cwd=ROOT, **kw)
    if r.returncode:
        fail(f"{' '.join(map(str, args[:4]))} ... exited {r.returncode}")
    return r


def hashes(data):
    return {"size": len(data), "crc32": f"{zlib.crc32(data) & 0xFFFFFFFF:08X}",
            "md5": hashlib.md5(data).hexdigest(), "sha1": hashlib.sha1(data).hexdigest()}


def skill():
    from skill import SCRIPTS
    return Path(SCRIPTS)


def japanese_in_strings():
    r = subprocess.run([sys.executable, "-X", "utf8", str(skill() / "jp_left.py"), str(BUILT), "--tbl", "tbl/jp.tbl",
                        "--min", "2", "--range", TEXT_BANKS, "--limit", "1000000"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8")   # exits 1 whenever it lists runs: pointer tables always do
    if r.returncode not in (0, 1) or "Japanese runs" not in r.stdout:
        fail(f"jp_left.py failed: {r.stderr[-300:]}")
    out = r.stdout
    spans = sorted((o, o + n, sid) for sid, (o, n) in json.loads((ROOT / "build" / "segs.json").read_text()).items())
    starts = [s[0] for s in spans]
    import bisect
    hits = []
    for m in re.finditer(r"^0x([0-9A-F]+)\s+(\d+)B\s+(.*)$", out, re.M):
        o, n = int(m[1], 16), int(m[2])
        i = bisect.bisect_right(starts, o + n - 1) - 1
        if i >= 0 and spans[i][1] > o:
            hits.append((spans[i][2], m[3]))
    return hits


def readme(ver, base, patched, test):
    name =f"Zero4ChampRR_EN_v{ver}{'_test' if test else ''}.bps"
    return f"""Zero 4 Champ RR - English translation, version {ver}{' (TEST BUILD, not a release)' if test else ''}
=========================================================================

Unofficial English fan translation of Zero 4 Champ RR (ゼロヨンチャンプRR), Super Famicom, Media Rings, 1994.
This archive holds only a patch. No ROM data is included; do not ask for or share patched ROMs.

APPLYING THE PATCH
  Use a BPS patcher (Floating IPS, beat, or https://www.marcrobledo.com/RomPatcher.js/) to apply
  {name} to your own unheadered dump of the Japanese game:

    Zero 4 Champ RR (Japan) (Rev 1).sfc   (No-Intro)
    Size   {base['size']} bytes
    CRC32  {base['crc32']}
    MD5    {base['md5']}
    SHA-1  {base['sha1']}

  If your file is 512 bytes larger it has a copier header: remove it first. The patch expands the ROM to
  3 MB (the English text needs the room). Patched result:

    Size   {patched['size']} bytes
    CRC32  {patched['crc32']}
    SHA-1  {patched['sha1']}

PLAYING
  Tested in {EMULATOR} (needs the DSP-1 firmware). Start from a cold boot: savestates made with the
  Japanese game or another patch version will not work.

KNOWN ISSUES
  See https://github.com/lasombra49/zero4-champ-rr-english/issues for the current list.

CREDITS
  Translation and hacking: lasombra49, with extensive AI assistance (Claude by Anthropic).
  Original game (c) 1994 Media Rings. This project is not affiliated with Media Rings or its successors.
  Corrections are very welcome: report them on the issue tracker above.
"""


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="release version, e.g. 1.0")
    ap.add_argument("--force", action="store_true", help="overwrite this version's existing files")
    ap.add_argument("--test", action="store_true", help="skip the visual-QA gate; name files *_test")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"\d+\.\d+(\.\d+)?", a.version):
        fail("--version must look like 1.0 or 1.0.1")
    tag = f"v{a.version}{'_test' if a.test else ''}"
    out = ROOT / "release" / tag
    if out.exists() and not a.force:
        fail(f"{out} exists (use --force to overwrite)")
    env = dict(os.environ, MESEN=os.environ.get("MESEN", str(ROOT / "tools" / "mesen" / "Mesen")))

    step("1 build")
    run([sys.executable, "-X", "utf8", "build.py"])
    step("2 tests + lint")
    run([sys.executable, "-X", "utf8", "tools/check.py"])
    step("3 smoke boot")
    run([sys.executable, "-X", "utf8", str(skill() / "emu.py"), str(BUILT), "--out", "work/qa/release_smoke",
         "--route", "tools/routes/boot.txt", "--smoke"], env=env)
    step("4 Japanese inside inserted strings")
    hits = japanese_in_strings()
    for sid, text in hits[:20]:
        print(f"   {sid}: {text}")
    if hits:
        fail(f"{len(hits)} Japanese runs inside inserted strings (above)")
    step("5 visual-QA gate")
    if a.test:
        print("   skipped (--test)")
    else:
        run([sys.executable, "-X", "utf8", str(skill() / "qa_gate.py"), "check", "work/qa/manifest.tsv",
             "work/qa/verdicts"])
    step("6 debug tool off")
    orig, built = ORIG.read_bytes(), BUILT.read_bytes()
    o, n = DEBUG_SITE
    if built[o:o + n] != orig[o:o + n]:
        fail("the opcode fetch at $00:8D4B is patched: this is a debug build")

    step("7 patch")
    out.mkdir(parents=True, exist_ok=True)
    final = ROOT / "build" / f"zero4rr_en_{tag}.sfc"
    bps = out / f"Zero4ChampRR_EN_{tag}.bps"
    run([sys.executable, "-X", "utf8", str(skill() / "bps.py"), "snes-checksum", str(BUILT), "--out", str(final)])
    run([sys.executable, "-X", "utf8", str(skill() / "bps.py"), "make", str(ORIG), str(final), str(bps)])
    check = out / "reapplied.sfc"
    run([sys.executable, "-X", "utf8", str(skill() / "bps.py"), "apply", str(ORIG), str(bps), str(check)])
    if check.read_bytes() != final.read_bytes():
        fail("the patch applied to a clean original does not give the patched ROM")
    check.unlink()

    step("8 README + zip")
    base, patched = hashes(orig), hashes(final.read_bytes())
    (out / "README.txt").write_text(readme(a.version, base, patched, a.test), encoding="utf-8", newline="\r\n")
    z = out / f"Zero4ChampRR_EN_{tag}.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(bps, bps.name)
        zf.write(out / "README.txt", "README.txt")
    print(f"done: {z}\n  patched CRC32 {patched['crc32']}, playable image {final.relative_to(ROOT)}")
    print("  not published: uploading a release is the user's call")


if __name__ == "__main__":
    main(sys.argv[1:])
