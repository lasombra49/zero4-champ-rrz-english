"""Zero4 Champ RR-Z LZ codec (decompressor at $81:8CDE, docs/re/graphics.md) and the graphics table at $C5:0000.

    python -X utf8 tools/lz.py list                list table entries: index, pointer, vram word, flag, sizes
    python -X utf8 tools/lz.py dump OFFSET OUT     decompress the block at a file offset (or $BB:AAAA)
    python -X utf8 tools/lz.py test                roundtrip every table block (decompress -> compress -> decompress)

Stream: 16-bit flag words (LE), bits used LSB first; the next word is read right after the 16th bit is used
(before that bit's payload).
  1                 literal byte
  0 0 b b           short match: length 2 + bb (first bit high), next byte = offset - 256 (back 1..256)
  0 1               long match: word w (lo, hi): back distance 8192 - ((hi >> 3) << 8 | lo);
                    length = (hi & 7) + 2, or if hi & 7 == 0 an extra byte n: n == 0 end, n == 1 no-op, else n + 1
Table at $C5:0000: 6-byte entries (pointer lo hi bank, 00, VRAM word address >> 8, flag) until a non-$C0+ bank.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
TABLE = 0x050000


def file_off(a):
    """$BB:AAAA (HiROM, map $31) or a plain file offset -> file offset."""
    return ((a >> 16) & 0x3F) << 16 | (a & 0xFFFF) if a >= 0x400000 else a


def decompress(d, off):
    """Return (output bytes, end offset of the packed stream)."""
    out = bytearray()
    p = off + 2
    flags = d[off] | d[off + 1] << 8
    left = 16

    def bit():  # the next flag word is read as soon as the 16th bit is used, before that bit's payload
        nonlocal flags, left, p
        b = flags & 1
        flags >>= 1
        left -= 1
        if left == 0:
            flags = d[p] | d[p + 1] << 8
            p += 2
            left = 16
        return b

    while True:
        if bit():
            out.append(d[p])
            p += 1
            continue
        if bit():
            lo, hi = d[p], d[p + 1]
            p += 2
            dist = 8192 - ((hi >> 3) << 8 | lo)
            n = hi & 7
            if n:
                n += 2
            else:
                x = d[p]
                p += 1
                if x == 0:
                    return bytes(out), p
                if x == 1:
                    continue
                n = x + 1
        else:
            n = (bit() << 1 | bit()) + 2
            dist = 256 - d[p]
            p += 1
        if dist > len(out):
            raise ValueError(f"match before start at {p:06X}")
        s = len(out) - dist
        for i in range(n):
            out.append(out[s + i])


def compress(data):
    """Greedy LZ encoder for this format (equivalent output, not byte-identical to the original)."""
    out = bytearray()
    bits = []  # list of (bit) and the payload bytes interleaved by group
    groups = []  # each: (list of bits, bytes)

    def emit(bitlist, payload):
        groups.append((bitlist, payload))

    i = 0
    n = len(data)
    while i < n:
        best_len, best_dist = 0, 0
        lo = max(0, i - 8191)
        maxlen = min(256, n - i)
        # simple search; data blocks are small (<= 32 KB)
        j = i - 1
        while j >= lo:
            if data[j] == data[i]:
                k = 1
                while k < maxlen and data[j + k] == data[i + k]:
                    k += 1
                if k > best_len:
                    best_len, best_dist = k, i - j
                    if k == maxlen:
                        break
            j -= 1
        if best_len >= 2 and best_dist <= 256 and best_len <= 5:
            L = best_len - 2
            emit([0, 0, L >> 1, L & 1], bytes([256 - best_dist]))
        elif best_len >= 3:
            v = 8192 - best_dist
            lo_b, hi5 = v & 0xFF, v >> 8
            if best_len <= 9:
                emit([0, 1], bytes([lo_b, hi5 << 3 | (best_len - 2)]))
            else:
                emit([0, 1], bytes([lo_b, hi5 << 3, best_len - 1]))
        elif best_len == 2 and best_dist <= 256:
            emit([0, 0, 0, 0], bytes([256 - best_dist]))
        else:
            best_len = 1
            emit([1], bytes([data[i]]))
        i += best_len
    emit([0, 1], bytes([0, 0, 0]))
    # pack: a flag word is read when its first bit is needed, before that bit's payload
    stream = bytearray(b"\0\0")
    word_pos = 0
    nb = 0
    word = 0

    def put_bit(b):  # mirror of the decoder: a full word is closed and the next one opened at once
        nonlocal word_pos, nb, word
        word |= b << nb
        nb += 1
        if nb == 16:
            stream[word_pos:word_pos + 2] = word.to_bytes(2, "little")
            word_pos = len(stream)
            stream.extend(b"\0\0")
            nb = 0
            word = 0

    for bitlist, payload in groups:
        # the decoder reads bits for a short match before its offset byte; for a long match the word comes
        # after the 2 bits; all bits of a group precede its payload
        for b in bitlist:
            put_bit(b)
        stream.extend(payload)
    stream[word_pos:word_pos + 2] = word.to_bytes(2, "little")
    return bytes(stream)


def table(d):
    out = []
    o = TABLE
    while True:
        p = int.from_bytes(d[o:o + 3], "little")
        if not 0xC00000 <= p < 0x1000000:
            break
        out.append((len(out), o, p, d[o + 4] << 8, d[o + 5]))
        o += 6
    return out


def main():
    d = ROM.read_bytes()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "list":
        for i, o, p, vram, flag in table(d):
            try:
                data, end = decompress(d, file_off(p))
                info = f"packed {end - file_off(p):6d}  unpacked {len(data):6d}"
            except (ValueError, IndexError) as e:
                info = f"ERROR {e}"
            print(f"{i:3d}  {p:06X}  vram {vram:04X}  flag {flag:02X}  {info}")
    elif cmd == "dump":
        off = file_off(int(sys.argv[2].replace("$", "").replace(":", ""), 16))
        data, end = decompress(d, off)
        Path(sys.argv[3]).write_bytes(data)
        print(f"{len(data)} bytes from {off:06X}-{end:06X}")
    elif cmd == "test":
        bad = 0
        seen = set()
        for i, o, p, vram, flag in table(d):
            if p in seen:
                continue
            seen.add(p)
            try:
                data, _ = decompress(d, file_off(p))
            except (ValueError, IndexError):
                continue  # flag 00 / 7F entries are not LZ (raw or another format)
            packed = compress(data)
            again, end = decompress(packed, 0)
            if again != data or end != len(packed):
                bad += 1
                print(f"roundtrip FAIL entry {i} {p:06X}")
        print(f"{len(seen)} blocks, {bad} failures")
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
