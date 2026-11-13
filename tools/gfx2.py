"""Zero4 Champ RR-Z second graphics system: table at $D4:0000 and its codecs (loader $80:F636, docs/re/graphics.md).

    python -X utf8 tools/gfx2.py list              table entries: index, source, destination, kind, sizes
    python -X utf8 tools/gfx2.py dump INDEX OUT    decode one entry
    python -X utf8 tools/gfx2.py test              roundtrip every LZSS block (decode -> encode -> decode)

Table: 2048 entries x 6 bytes (source lo hi bank, destination lo hi bank), index = X & 0x7FF. A destination in bank 0
is a VRAM byte address (decoded into a WRAM buffer, then uploaded); bank $7E/$7F is WRAM.
Block, by its first byte b0:
  b0 == $FF      stored: u16 length, then the bytes (copied with MVN).
  b0 >= $80      LZSS ($80:FABD): u16 op count; ops in groups of 8 under a flag byte (LSB first):
                 1 = literal byte; 0 = match: lo, hi -> distance (lo | (hi & 0x0F) << 8) + 1,
                 length (hi >> 4) + 2, or if hi >> 4 == 0 a length byte + 18 (copied by MVN, A = length - 1).
  b0 <  $80      tile codec ($80:F677, RR's codec generalized): u16 tile count, u16 offset of the mode stream;
                 tile size by b0 & 0x0F: 0 = 16 (2bpp), 1 = 32 (4bpp), 2 = 64 (8bpp) bytes. Modes, 2 bits per tile
                 LSB first (2bpp: 1 bit, 0 -> mode 2, 1 -> mode 1): 0 zero tile; 1 mask (size/8 bytes, LSB first)
                 + literals; 2 as 1, then rows 1-7 of each 16-byte plane pair XORed with the row above; 3 raw tile
                 if b0 < $10, else as 1 then a running XOR over the bytes.
A destination bank $01-$7D sends the block to $80:F945 instead: the tools/lz.py codec.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402

TABLE = 0x140000
ENTRIES = 1413  # index & 0x7FF allows 2048, but entries from 1413 on are not blocks (none decodes): table end


def table(d):
    out = []
    for i in range(ENTRIES):
        e = d[TABLE + i * 6:TABLE + i * 6 + 6]
        src = int.from_bytes(e[:3], "little")
        dst = int.from_bytes(e[3:], "little")
        if 0xC00000 <= src < 0xC00000 + len(d):
            out.append((i, src, dst))
    return out


def lzss_decode(d, off):
    """Return (output, end offset). off points at b0."""
    nops = d[off + 1] | d[off + 2] << 8
    p = off + 3
    out = bytearray()
    done = 0
    while done < nops:
        flags = d[p]
        p += 1
        for _ in range(8):
            if done == nops:
                break
            if flags & 1:
                out.append(d[p])
                p += 1
            else:
                lo, hi = d[p], d[p + 1]
                p += 2
                dist = (lo | (hi & 0x0F) << 8) + 1
                n = hi >> 4
                if n:
                    n += 2  # the copy is MVN with A = length - 1
                else:
                    n = d[p] + 18
                    p += 1
                if dist > len(out):
                    raise ValueError(f"match before start at {p:06X}")
                s = len(out) - dist
                for k in range(n):
                    out.append(out[s + k])
            flags >>= 1
            done += 1
    return bytes(out), p


def lzss_encode(data, b0=0xFE):
    """Greedy encoder (equivalent, not byte-identical to the original)."""
    ops = []
    i, n = 0, len(data)
    while i < n:
        best, bd = 0, 0
        maxlen = min(273, n - i)
        for j in range(i - 1, max(-1, i - 4097), -1):
            if data[j] == data[i]:
                k = 1
                while k < maxlen and data[j + k] == data[i + k]:
                    k += 1
                if k > best:
                    best, bd = k, i - j
                    if k == maxlen:
                        break
        if best >= 3:
            dist = bd - 1
            if best <= 17:
                ops.append(bytes([dist & 0xFF, (dist >> 8) | (best - 2) << 4]))
            else:
                ops.append(bytes([dist & 0xFF, dist >> 8, best - 18]))
            i += best
        else:
            ops.append(None)  # literal
            ops[-1] = ("L", data[i])
            i += 1
    out = bytearray([b0]) + len(ops).to_bytes(2, "little")
    for g in range(0, len(ops), 8):
        grp = ops[g:g + 8]
        flags = 0
        body = bytearray()
        for k, op in enumerate(grp):
            if isinstance(op, tuple):
                flags |= 1 << k
                body.append(op[1])
            else:
                body += op
        out.append(flags)
        out += body
    return bytes(out)


def tile_decode(d, off):
    """$80:F677 tile codec (RR's codec, generalized). Return (output, end of data, end of mode stream)."""
    b0 = d[off]
    nib = b0 & 0x0F
    size = (16, 32, 64)[nib]
    nmask = size // 8
    count = d[off + 1] | d[off + 2] << 8
    ms = off + (d[off + 3] | d[off + 4] << 8)
    p = off + 5
    out = bytearray()
    for i in range(count):
        if nib == 0:  # 1 bit per tile: 0 -> mode 2, 1 -> mode 1
            mode = (2, 1)[d[ms + i // 8] >> (i % 8) & 1]
        else:
            mode = d[ms + i // 4] >> (2 * (i % 4)) & 3
        if mode == 0:
            out += bytes(size)
            continue
        if mode == 3 and b0 < 0x10:
            out += d[p:p + size]
            p += size
            continue
        mask = int.from_bytes(d[p:p + nmask], "little")
        p += nmask
        t = bytearray(size)
        for k in range(size):
            if mask >> k & 1:
                t[k] = d[p]
                p += 1
        if mode == 2:  # $80:F781: each 16-byte plane pair, rows 1-7 XORed with the row above
            for half in range(0, size, 16):
                for r in range(1, 8):
                    t[half + 2 * r] ^= t[half + 2 * r - 2]
                    t[half + 2 * r + 1] ^= t[half + 2 * r - 1]
        elif mode == 3:  # $80:F7FB: running XOR over the bytes
            for k in range(1, size):
                t[k] ^= t[k - 1]
        out += t
    end_modes = ms + ((count + 7) // 8 if nib == 0 else (count + 3) // 4)
    return bytes(out), p, end_modes


def tile_encode(data, b0=0x01):
    """Tile codec encoder (modes 0 = zero tile and 1 = mask + literals only; b0 & 15 picks the tile size)."""
    size = (16, 32, 64)[b0 & 0x0F]
    assert b0 & 0x0F and len(data) % size == 0, "2bpp (1 bit per tile) streams are not supported"
    count = len(data) // size
    body, modes = bytearray(), bytearray((count + 3) // 4)
    for i in range(count):
        t = data[i * size:(i + 1) * size]
        if not any(t):
            continue
        modes[i // 4] |= 1 << (2 * (i % 4))
        body += sum(1 << k for k in range(size) if t[k]).to_bytes(size // 8, "little")
        body += bytes(b for b in t if b)
    return bytes([b0]) + count.to_bytes(2, "little") + (5 + len(body)).to_bytes(2, "little") + body + modes


def sys1_decode(d, src, flag, vram):
    """A $C5:0000 entry: its 'flag' byte is the destination bank (loader $81:899E, same scheme as this table)."""
    return decode(d, src, flag << 16 | vram)


def decode(d, src, dst=0):
    off = lz.file_off(src)
    if 0 < dst >> 16 < 0x7E:  # $80:F945: the tools/lz.py codec; bank 01-0F = VRAM via buffer, 10 = $7F, else $7E
        data, end = lz.decompress(d, off)
        return "lz", data, end
    b0 = d[off]
    if b0 == 0xFF:
        n = d[off + 1] | d[off + 2] << 8
        return "raw", d[off + 3:off + 3 + n], off + 3 + n
    if b0 >= 0x80:
        data, end = lzss_decode(d, off)
        return "lzss", data, end
    data, end, mend = tile_decode(d, off)
    if end != off + (d[off + 3] | d[off + 4] << 8):
        raise ValueError(f"tile data ends at {end:06X}, mode stream starts elsewhere")
    return "tile", data, mend


def main():
    d = lz.ROM.read_bytes()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for i, src, dst in table(d):
            try:
                kind, data, end = decode(d, src, dst)
                info = f"{kind:5s} " + (f"packed {end - lz.file_off(src):6d} unpacked {len(data):6d}" if data else "")
            except (ValueError, IndexError) as e:
                info = f"ERROR {e}"
            print(f"{i:4d}  {src:06X}  dst {dst:06X}  {info}")
    elif cmd == "dump":
        i = int(sys.argv[2], 0)
        src, dst = {k: (s, t) for k, s, t in table(d)}[i]
        kind, data, end = decode(d, src, dst)
        Path(sys.argv[3]).write_bytes(data)
        print(kind, len(data))
    elif cmd == "test":
        bad, seen = 0, set()
        for i, src, dst in table(d):
            if src in seen:
                continue
            seen.add(src)
            try:
                kind, data, end = decode(d, src, dst)
            except (ValueError, IndexError):
                continue
            if kind != "lzss":
                continue
            enc = lzss_encode(data)
            again, e2 = lzss_decode(enc, 0)
            if again != data or e2 != len(enc):
                bad += 1
                print(f"roundtrip FAIL {i} {src:06X}")
        print(f"{len(seen)} blocks checked, {bad} failures")
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
