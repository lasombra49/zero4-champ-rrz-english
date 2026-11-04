"""Zero4 Champ RR tile-graphics codec (decompressor at $00:89C1, docs/re/graphics.md).

    python tools/z4gfx.py test                 roundtrip every known block (decompress -> compress -> decompress)
    python tools/z4gfx.py dump OFFSET OUT.bin  decompress the block at a file offset

Block: u16 ?, u16 tile count, u16 offset of the mode stream (from block start), tile data from byte 6.
Mode stream: 2 bits per 32-byte tile, LSB first, 4 tiles per byte.
  0 = 32 zero bytes; 1 = 32 raw bytes; 2 = 4 mask bytes (bit set = literal byte follows, LSB first) + literals;
  3 = as 2, then each 2-byte row pair r (r=1..7) of both halves is XORed with row r-1 (a prefix XOR down the rows).
compress() always picks the shortest valid mode per tile; the output is not byte-identical to the original
encoder, only equivalent (roundtrip tested)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Zero 4 Champ RR (Japan) (Rev 1).sfc"
KNOWN = [0x193648, 0x1A8022, 0x1AAA1B, 0x09874C, 0x098B96, 0x098002, 0x09836E, 0x062BDB]


def _masked(data, p):
    out = bytearray(32)
    mask = int.from_bytes(data[p:p + 4], "little")
    q = p + 4
    for i in range(32):
        if mask >> i & 1:
            out[i] = data[q]
            q += 1
    return out, q


def _unxor(t):
    t = bytearray(t)
    for half in (0, 16):
        for r in range(1, 8):
            for b in (0, 1):
                t[half + 2 * r + b] ^= t[half + 2 * (r - 1) + b]
    return t


def _xor(t):  # inverse of _unxor
    t = bytearray(t)
    for half in (0, 16):
        for r in range(7, 0, -1):
            for b in (0, 1):
                t[half + 2 * r + b] ^= t[half + 2 * (r - 1) + b]
    return t


def decompress(data, off=0):
    """Return (tiles bytes, end offset of the data part, end offset of the mode stream)."""
    n = int.from_bytes(data[off + 2:off + 4], "little")
    modes = off + int.from_bytes(data[off + 4:off + 6], "little")
    p = off + 6
    out = bytearray()
    for i in range(n):
        m = data[modes + i // 4] >> (2 * (i % 4)) & 3
        if m == 0:
            out += bytes(32)
        elif m == 1:
            out += data[p:p + 32]
            p += 32
        else:
            t, p = _masked(data, p)
            out += _unxor(t) if m == 3 else t
    return bytes(out), p, modes + (n + 3) // 4


def _mask_enc(t):
    mask = sum(1 << i for i, b in enumerate(t) if b)
    return mask.to_bytes(4, "little") + bytes(b for b in t if b)


def compress(tiles, head0=b"\x00\x00"):
    assert len(tiles) % 32 == 0
    n = len(tiles) // 32
    body, modes = bytearray(), bytearray((n + 3) // 4)
    for i in range(n):
        t = tiles[32 * i:32 * i + 32]
        cands = [(1, bytes(t))]
        if not any(t):
            cands.append((0, b""))
        cands.append((2, _mask_enc(t)))
        cands.append((3, _mask_enc(_xor(t))))
        m, enc = min(cands, key=lambda c: len(c[1]))
        modes[i // 4] |= m << (2 * (i % 4))
        body += enc
    head = bytes(head0) + n.to_bytes(2, "little") + (6 + len(body)).to_bytes(2, "little")
    return head + bytes(body) + bytes(modes)


def main(a):
    rom = ROM.read_bytes()
    if a[0] == "test":
        bad = 0
        for o in KNOWN:
            t, pend, mend = decompress(rom, o)
            c = compress(t, rom[o:o + 2])
            ok = decompress(c)[0] == t
            bad += not ok
            print(f"{o:06X}: {len(t) // 32} tiles, orig {mend - o} B, ours {len(c)} B, roundtrip {'ok' if ok else 'FAIL'}")
        sys.exit(1 if bad else 0)
    if a[0] == "dump":
        t = decompress(rom, int(a[1], 16))[0]
        Path(a[2]).write_bytes(t)
        print(f"{a[2]}: {len(t)} bytes ({len(t) // 32} tiles)")


if __name__ == "__main__":
    main(sys.argv[1:])
