"""Release package: build, check everything, make the BPS patch and zip it with a README (never publishes).

    python3 -X utf8 tools/release.py --version 1.0 [--force] [--test]

Ported from RR's tools/rr/release.py. Stops at the first failure:
  1. build.py (release build)                          5. release gates: qa_gate.py check on every manifest
  2. tools/check.py (gfx, identity, roundtrip, lint)      (story pass + visual sweep), docs/polish.md has no
  3. smoke boot in Mesen (title -> car screen)                unticked line
  4. no Japanese left: every script segment and         6. SNES checksum fixed on a copy, BPS made, re-applied
     Gambling Demon scene has English with no kana/        to a clean original and compared byte for byte
     kanji, and jp_left.py finds no Japanese run of     7. README.txt with the base / patched hashes, zip
     3+ in the text banks $F0-$F7 (2-byte hits are
     control-code pairs that decode as kana)
RR-Z has no debug ROM patch (warp.py drives Mesen through Lua), so RR's "debug tool off" step has nothing to check.
Output: release/v<version>/ (gitignored): Zero4ChampRRZ_EN_v<version>.bps, README.txt, the zip; the playable
patched image goes to build/zero4rrz_en_v<version>.sfc. An existing version's folder is never overwritten without
--force. --test skips step 5 and names everything ..._test (for sharing a test patch, not a release).
Publishing (GitHub release, upload) is the user's call, not this script's."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
ORIG = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
BUILT = ROOT / "build" / "zero4rrz_en.sfc"
TEXT_BANKS = "300000-37FFFF"          # relocated script text (build.py FREE_START..FREE_END)
MANIFESTS = ["work/qa/story/manifest.tsv", "work/qa/sweep/manifest.tsv"]
EMULATOR = "Mesen 2.2.1"
JP_CHAR = re.compile(r"[぀-ヿ一-鿿｡-ﾟ]")
CODES = re.compile(r"\{[^}]*\}")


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


def japanese_left():
    """Problems: segments without English or with kana/kanji in it, and Japanese runs in the built text banks."""
    hits = []
    for f in sorted((ROOT / "script").glob("*.json")):
        for s in json.loads(f.read_text(encoding="utf-8"))["segments"]:
            if not s["en"]:
                hits.append(f"{s['id']}: no English")
            elif JP_CHAR.search(CODES.sub("", s["en"]).replace("♡", "")):
                hits.append(f"{s['id']}: Japanese in the English: {s['en'][:60]}")
    for s in json.loads((ROOT / "script" / "gamble" / "gamble.json").read_text(encoding="utf-8"))["scenes"]:
        if not s["en"] or JP_CHAR.search(CODES.sub("", s["en"])):
            hits.append(f"gamble {s['id']}: missing or Japanese English")
    r = subprocess.run([sys.executable, "-X", "utf8", str(skill() / "jp_left.py"), str(BUILT), "--tbl", "tbl/jp.tbl",
                        "--min", "3", "--range", TEXT_BANKS, "--limit", "1000000"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8")
    if r.returncode not in (0, 1) or "Japanese runs" not in r.stdout:
        fail(f"jp_left.py failed: {r.stderr[-300:]}")
    hits += [f"ROM {m[1]}: {m[2]}" for m in re.finditer(r"^0x([0-9A-F]+)\s+\d+B\s+(.*)$", r.stdout, re.M)]
    return hits


def readme(ver, base, patched, test):
    name = f"Zero4ChampRRZ_EN_v{ver}{'_test' if test else ''}.bps"
    return f"""Zero 4 Champ RR-Z - English translation, version {ver}{' (TEST BUILD, not a release)' if test else ''}
=========================================================================

Unofficial English fan translation of Zero 4 Champ RR-Z (ゼロヨンチャンプRR-Z), Super Famicom, Media Rings, 1995.
This archive holds only a patch. No ROM data is included; do not ask for or share patched ROMs.

APPLYING THE PATCH
  Use a BPS patcher (Floating IPS, beat, or https://www.marcrobledo.com/RomPatcher.js/) to apply
  {name} to your own unheadered dump of the Japanese game:

    Zero 4 Champ RR-Z (Japan).sfc   (No-Intro)
    Size   {base['size']} bytes
    CRC32  {base['crc32']}
    MD5    {base['md5']}
    SHA-1  {base['sha1']}

  If your file is 512 bytes larger it has a copier header: remove it first. The patch expands the ROM to
  4 MB (the English text and graphics need the room). Patched result:

    Size   {patched['size']} bytes
    CRC32  {patched['crc32']}
    SHA-1  {patched['sha1']}

PLAYING
  Tested in {EMULATOR}. Start from a cold boot: savestates made with the Japanese game or another patch
  version will not work. Battery saves (SRAM) from the Japanese game carry over.

KNOWN ISSUES
  See https://github.com/lasombra49/zero4-champ-rrz-english/issues for the current list.

CREDITS
  Translation and hacking: lasombra49, with extensive AI assistance (Claude by Anthropic).
  Builds on the team's English translation of Zero 4 Champ RR.
  Original game (c) 1995 Media Rings. This project is not affiliated with Media Rings or its successors.
  Corrections are very welcome: report them on the issue tracker above.
"""


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="release version, e.g. 1.0")
    ap.add_argument("--force", action="store_true", help="overwrite this version's existing files")
    ap.add_argument("--test", action="store_true", help="skip the QA gates; name files *_test")
    ap.add_argument("--waive-review", metavar="REASON", help="release build without the qa_gate verdict check, only "
                    "on the user's decision; REASON is written to release/<tag>/gate_waiver.txt (polish.md still checked)")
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
         "--route", "tools/routes/ministory.txt", "--frames", "1100", "--smoke"], env=env)   # car screen
    step("4 Japanese left")
    hits = japanese_left()
    for h in hits[:20]:
        print(f"   {h}")
    if hits:
        fail(f"{len(hits)} Japanese leftovers (above)")
    step("5 release gates")
    if a.test:
        print("   skipped (--test)")
    else:
        if a.waive_review:
            print(f"   review verdict check WAIVED by the user: {a.waive_review}")
        else:
            run([sys.executable, "-X", "utf8", "tools/qa_records.py", "restore"])   # verdicts kept in git
            for m in MANIFESTS:
                if not (ROOT / m).exists():
                    fail(f"{m} missing: run that QA pass first")
                run([sys.executable, "-X", "utf8", str(skill() / "qa_gate.py"), "check", m,
                     str(Path(m).parent / "verdicts")])
        open_items = [l for l in (ROOT / "docs" / "polish.md").read_text(encoding="utf-8").splitlines()
                      if l.lstrip().startswith("- [ ]")]
        if open_items:
            fail(f"docs/polish.md has {len(open_items)} unticked lines")

    step("6 patch")
    orig = ORIG.read_bytes()
    out.mkdir(parents=True, exist_ok=True)
    final = ROOT / "build" / f"zero4rrz_en_{tag}.sfc"
    bps = out / f"Zero4ChampRRZ_EN_{tag}.bps"
    run([sys.executable, "-X", "utf8", str(skill() / "bps.py"), "snes-checksum", str(BUILT), "--out", str(final)])
    run([sys.executable, "-X", "utf8", str(skill() / "bps.py"), "make", str(ORIG), str(final), str(bps)])
    check = out / "reapplied.sfc"
    run([sys.executable, "-X", "utf8", str(skill() / "bps.py"), "apply", str(ORIG), str(bps), str(check)])
    if check.read_bytes() != final.read_bytes():
        fail("the patch applied to a clean original does not give the patched ROM")
    check.unlink()

    if a.waive_review:   # the record of what was not re-checked stays with the release (not in the zip)
        (out / "gate_waiver.txt").write_text(f"Review verdict check waived by the user.\nReason: {a.waive_review}\n",
                                             encoding="utf-8")
    step("7 README + zip")
    base, patched = hashes(orig), hashes(final.read_bytes())
    (out / "README.txt").write_text(readme(a.version, base, patched, a.test), encoding="utf-8", newline="\r\n")
    z = out / f"Zero4ChampRRZ_EN_{tag}.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(bps, bps.name)
        zf.write(out / "README.txt", "README.txt")
    print(f"done: {z}\n  patched CRC32 {patched['crc32']}, playable image {final.relative_to(ROOT)}")
    print("  not published: uploading a release is the user's call")


if __name__ == "__main__":
    main(sys.argv[1:])
