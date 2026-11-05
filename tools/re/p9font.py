"""Read a Plan 9 font (.font + subfont files, e.g. plan9port's font/shinonome/k12.font) into {codepoint: bitmap}.

Bitmaps are numpy uint8 arrays (height x width, 1 = ink). Handles compressed and uncompressed k1 images.

    from p9font import load_font; glyphs = load_font("…/shinonome/k12.font")
"""
from pathlib import Path

import numpy as np


def _image(data, pos):
    """Parse a Plan 9 image at data[pos:]; returns (array of ink bits, rect, new pos)."""
    compressed = data.startswith(b"compressed\n", pos)
    if compressed:
        pos += 11
    hdr = data[pos:pos + 60].split()
    chan, minx, miny, maxx, maxy = hdr[0], *map(int, hdr[1:5])
    pos += 60
    assert chan in (b"k1", b"m1"), chan
    w, h = maxx - minx, maxy - miny
    bpl = (maxx + 7) // 8 - minx // 8  # bytes per line for 1 bpp
    if not compressed:
        raw = data[pos:pos + bpl * h]
        pos += bpl * h
    else:
        out = bytearray()
        y = miny
        while y < maxy:
            by, nb = int(data[pos:pos + 12]), int(data[pos + 12:pos + 24])
            pos += 24
            blk, end = pos, pos + nb
            while blk < end:
                c = data[blk]
                if c & 0x80:
                    n = (c & 0x7F) + 1
                    out += data[blk + 1:blk + 1 + n]
                    blk += 1 + n
                else:
                    n = (c >> 2) + 3
                    off = ((c & 3) << 8 | data[blk + 1]) + 1
                    for _ in range(n):
                        out.append(out[-off])
                    blk += 2
            pos = end
            y = by
        raw = bytes(out)
    bits = np.unpackbits(np.frombuffer(raw[:bpl * h], np.uint8)).reshape(h, bpl * 8)
    bits = bits[:, minx % 8:minx % 8 + w]
    # subfont images store ink as 1 (checked on shinonome k12: 元 renders upright with no inversion)
    return bits, (minx, miny, maxx, maxy), pos


def load_subfont(path):
    data = Path(path).read_bytes()
    img, (minx, miny, _, _), pos = _image(data, 0)
    n, height, ascent = map(int, data[pos:pos + 36].split())
    pos += 36
    chars = []
    for i in range(n + 1):
        f = data[pos + 6 * i:pos + 6 * i + 6]
        chars.append((f[0] | f[1] << 8, f[2], f[3], f[4] - 256 if f[4] > 127 else f[4], f[5]))
    glyphs = []
    for i in range(n):
        x0, top, bottom, left, width = chars[i]
        x1 = chars[i + 1][0]
        g = np.zeros((height, max(width, 1)), np.uint8)
        part = img[top - miny:bottom - miny, x0 - minx:x1 - minx]
        g[top:bottom, max(left, 0):max(left, 0) + part.shape[1]] = part[:, :g.shape[1] - max(left, 0)]
        glyphs.append(g)
    return glyphs


def load_font(path):
    path = Path(path)
    lines = path.read_text().splitlines()
    out = {}
    for line in lines[1:]:
        f = line.split()
        if len(f) < 3:
            continue
        lo, hi, name = int(f[0], 0), int(f[1], 0), f[2]
        off = int(f[3], 0) if len(f) > 3 else 0
        try:
            sub = load_subfont(path.parent / name)
        except (FileNotFoundError, AssertionError):
            continue
        for cp in range(lo, hi + 1):
            if 0 <= cp - lo + off < len(sub):
                out[cp] = sub[cp - lo + off]
    return out


if __name__ == "__main__":
    import sys
    g = load_font(sys.argv[1])
    print(len(g), "glyphs")
    for ch in sys.argv[2:]:
        a = g[ord(ch)]
        print(ch, a.shape)
        print("\n".join("".join("#" if v else "." for v in row) for row in a))
