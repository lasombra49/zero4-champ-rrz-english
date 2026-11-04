"""Static sweep: find every compressed tile block in the ROM (format: tools/z4gfx.py).
python tools/re/blocks.py -> work/re/blocks.json (offset, tiles) and work/re/blocks/<offset>.bin (decompressed)

A block is accepted when its header is plausible and decoding its tile data ends exactly at the mode stream
offset the header names (the game's encoder writes the mode stream right after the data), with at least one
non-zero tile. Overlapping hits keep the larger block."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import z4gfx  # noqa: E402


def check(rom, o):
    n = int.from_bytes(rom[o + 2:o + 4], "little")
    moff = int.from_bytes(rom[o + 4:o + 6], "little")
    if not (1 <= n <= 1024) or moff < 6 or o + moff + (n + 3) // 4 > len(rom):
        return None
    modes = o + moff
    p = o + 6
    nz = 0
    for i in range(n):
        m = rom[modes + i // 4] >> (2 * (i % 4)) & 3
        if m == 1:
            p += 32
            nz += 1
        elif m:
            mask = int.from_bytes(rom[p:p + 4], "little")
            p += 4 + bin(mask).count("1")
            nz += 1
        if p > modes:
            return None
    if p != modes or nz == 0:
        return None
    # the unused tail of the last mode byte must be zero (encoder leaves it 0)
    if n % 4 and rom[modes + n // 4] >> (2 * (n % 4)):
        return None
    return n, modes + (n + 3) // 4 - o


def main():
    rom = z4gfx.ROM.read_bytes()
    hits = []
    for o in range(0, len(rom) - 8):
        r = check(rom, o)
        if r and r[0] >= 2:
            hits.append((o, r[0], r[1]))
    hits.sort(key=lambda h: -h[2])
    keep, used = [], []
    for o, n, size in hits:
        if any(not (o + size <= a or b <= o) for a, b in used):
            continue
        keep.append((o, n, size))
        used.append((o, o + size))
    keep.sort()
    out = ROOT / "work" / "re" / "blocks"
    out.mkdir(parents=True, exist_ok=True)
    for o, n, size in keep:
        (out / f"{o:06X}.bin").write_bytes(z4gfx.decompress(rom, o)[0])
    (ROOT / "work" / "re" / "blocks.json").write_text(json.dumps(
        [{"off": f"{o:06X}", "tiles": n, "size": size} for o, n, size in keep], indent=1))
    known = set(z4gfx.KNOWN)
    print(f"{len(keep)} blocks; known ones found: {sum(o in known for o, _, _ in keep)}/{len(known)}")


if __name__ == "__main__":
    main()
