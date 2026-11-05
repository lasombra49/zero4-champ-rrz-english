"""Static sweep of RR-Z graphics: decode every block of the $C5:0000 table (tools/lz.py) and render it as tile sheets
with a label per block, for reading graphics text by eye (docs/re/graphics.md).

    python -X utf8 tools/re/gfxsheet.py OUTDIR [--fmt snes4|snes2] [--cols 32] [--zoom 2] [--per-page 1600]

Prints every block it skipped and why. Non-LZ entries (flag 00 / 7F) are rendered raw up to the next block start.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import lz  # noqa: E402


def tile_planar(data, o, bpp):
    px = [[0] * 8 for _ in range(8)]
    for y in range(8):
        for plane in range(bpp):
            b = data[o + (plane // 2) * 16 + y * 2 + (plane & 1)] if o + 32 <= len(data) or bpp == 2 else 0
            for x in range(8):
                if b >> (7 - x) & 1:
                    px[y][x] |= 1 << plane
    return px


def render_block(data, bpp, cols, zoom):
    size = 8 * bpp
    n = len(data) // size
    rows = max(1, (n + cols - 1) // cols)
    img = Image.new("L", (cols * 8, rows * 8), 0)
    pix = img.load()
    scale = 255 // ((1 << bpp) - 1)
    for t in range(n):
        tx, ty = (t % cols) * 8, (t // cols) * 8
        px = tile_planar(data, t * size, bpp)
        for y in range(8):
            for x in range(8):
                pix[tx + x, ty + y] = px[y][x] * scale
    return img.resize((img.width * zoom, img.height * zoom), Image.NEAREST)


def blocks(d):
    ents = lz.table(d)
    starts = sorted({lz.file_off(p) for _, _, p, _, _ in ents})
    seen = set()
    for i, o, p, vram, flag in ents:
        off = lz.file_off(p)
        if off in seen:
            print(f"skip entry {i}: same block as an earlier entry ({p:06X})")
            continue
        seen.add(off)
        import gfx2
        try:  # flag = destination bank: 01-7D LZ, else the system-2 codecs
            kind, data, _ = gfx2.sys1_decode(d, p, flag, vram)
        except (ValueError, IndexError) as e:
            print(f"skip entry {i}: {e}")
            continue
        yield i, p, vram, flag, kind, data


def blocks_gfx2(d):
    import gfx2
    seen = set()
    for i, src, dst in gfx2.table(d):
        if src in seen:
            print(f"skip entry {i}: same block as an earlier entry ({src:06X})")
            continue
        seen.add(src)
        try:
            kind, data, _ = gfx2.decode(d, src, dst)
        except (ValueError, IndexError) as e:
            print(f"skip entry {i}: {e}")
            continue
        if dst >> 16 == 0x7E and 0x2000 <= dst & 0xFFFF < 0x2400 and len(data) <= 0x200:
            print(f"skip entry {i}: palette ({len(data)} bytes to {dst:06X})")
            continue
        yield i, src, dst, d[lz.file_off(src)], kind, data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--system", default="c5", choices=["c5", "d4"], help="c5 = $C5:0000 table, d4 = $D4:0000")
    ap.add_argument("--fmt", default="snes4", choices=["snes4", "snes2", "snes8"])
    ap.add_argument("--cols", type=int, default=32)
    ap.add_argument("--zoom", type=int, default=2)
    ap.add_argument("--per-page", type=int, default=1100, help="max pixel height of a page before zoom")
    ap.add_argument("--only", default="", help="comma-separated table indices to render (default all)")
    a = ap.parse_args()
    only = {int(x) for x in a.only.split(",") if x}
    bpp = {"snes2": 2, "snes4": 4, "snes8": 8}[a.fmt]
    d = lz.ROM.read_bytes()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    page, items, h = 0, [], 0
    index = []

    def flush():
        nonlocal page, items, h
        if not items:
            return
        W = a.cols * 8 * a.zoom
        img = Image.new("RGB", (W, sum(im.height + 14 for _, im in items)), (40, 0, 60))
        dr = ImageDraw.Draw(img)
        y = 0
        for label, im in items:
            dr.text((2, y + 1), label, fill=(255, 255, 0))
            img.paste(im.convert("RGB"), (0, y + 14))
            y += im.height + 14
        img.save(out / f"page{page:02d}.png")
        page += 1
        items, h = [], 0

    for i, p, vram, flag, kind, data in (blocks(d) if a.system == "c5" else blocks_gfx2(d)):
        if only and i not in only:
            continue
        im = render_block(data, bpp, a.cols, a.zoom)
        if a.system == "c5":
            label = f"#{i} {p:06X} vram {vram:04X} flag {flag:02X} {kind} {len(data)}B"
        else:
            label = f"#{i} {p:06X} dst {vram:06X} b0 {flag:02X} {kind} {len(data)}B"
        index.append(f"page{page:02d}  {label}")
        if h and h + im.height // a.zoom > a.per_page:
            flush()
            index[-1] = f"page{page:02d}  {label}"
        items.append((label, im))
        h += im.height // a.zoom + 7
    flush()
    (out / "index.txt").write_text("\n".join(index) + "\n")
    print(f"{page} pages in {out}")


if __name__ == "__main__":
    main()
