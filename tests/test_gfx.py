"""Graphics codecs (docs/re/graphics.md): every block of both tables decodes, the sizes match what the game was seen to
unpack in Mesen, and the encoders roundtrip a sample of blocks. Skips (exit 0) when the ROM is absent."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
if not (ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc").exists():
    print("skip: no ROM")
    sys.exit(0)

import gfx2  # noqa: E402
import lz  # noqa: E402

d = lz.ROM.read_bytes()
bad = 0

# $C5:0000 table: sizes logged at boot by tools/lua/lzlog.lua (src -> packed, unpacked)
seen = {0xC80557: (2988, 5632), 0xC7E2FE: (454, 1920), 0xC81107: (6660, 11840), 0xC83097: (5609, 30720),
        0xC84F37: (1367, 3584), 0xC7C04E: (8865, 14496), 0xC25F40: (1747, 8192)}
for src, (packed, unpacked) in seen.items():
    data, end = lz.decompress(d, lz.file_off(src))
    if (end - lz.file_off(src), len(data)) != (packed, unpacked):
        print(f"lz {src:06X}: got {end - lz.file_off(src)}/{len(data)}, game {packed}/{unpacked}")
        bad += 1
n_lz = 0
for i, o, p, vram, flag in lz.table(d):
    try:  # the flag byte is a destination bank: 01-7D = LZ, else the system-2 codecs
        kind, _, _ = gfx2.sys1_decode(d, p, flag, vram)
        n_lz += kind == "lz"
    except (ValueError, IndexError) as e:
        print(f"sys1 entry {i} ({p:06X}, flag {flag:02X}) does not decode: {e}")
        bad += 1

kinds = {}
for i, src, dst in gfx2.table(d):
    try:
        kind, data, _ = gfx2.decode(d, src, dst)
        kinds[kind] = kinds.get(kind, 0) + 1
    except (ValueError, IndexError) as e:
        print(f"gfx2 entry {i} ({src:06X}): {e}")
        bad += 1

# encoder samples (the full roundtrips are `tools/lz.py test` and `tools/gfx2.py test`; too slow for every commit)
for src in (0xC7E2FE, 0xC84F37):
    data, _ = lz.decompress(d, lz.file_off(src))
    if lz.decompress(lz.compress(data), 0)[0] != data:
        print(f"lz roundtrip failed for {src:06X}")
        bad += 1
for i, src, dst in gfx2.table(d)[:40]:
    kind, data, _ = gfx2.decode(d, src, dst)
    if kind == "lzss" and gfx2.lzss_decode(gfx2.lzss_encode(data), 0)[0] != data:
        print(f"lzss roundtrip failed for entry {i}")
        bad += 1

print(f"lz table: {n_lz} LZ blocks; d4 table: {kinds}; {bad} problems")
sys.exit(1 if bad else 0)
