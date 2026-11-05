"""Find Japanese text in the RR-Z ROM that the global message table ($CF:4A41) does not reach.

    python -X utf8 tools/re/textscan.py [--min 6] [--out work/re/textscan.tsv]

A candidate is a run that decodes with tbl/jp.tbl, holds at least --min kana/kanji and is mostly kana/kanji.
Runs inside table messages are dropped. Output: file offset, HiROM address, length, text.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from tbl import Table  # noqa: E402

TABLE, COUNT = 0x0F4A41, 4510
KANA = re.compile(r"[぀-ヿ一-鿿]")


def table_spans(z, t):
    spans = []
    for k in range(COUNT):
        i = TABLE + 3 * k
        e = (z[i + 2] & 0x3F) << 16 | int.from_bytes(z[i:i + 2], "little")
        if z[e] == 0xFF:  # unused slots point at padding (3508, 3509)
            continue
        spans.append((e, e + t.decode(z, e, maxlen=4000)[1]))
    return spans


def chars(text):
    """Split decoded text into display units: one char, or one {token}."""
    return re.findall(r"\{[^}]*\}|.", text)


def bigrams(text):
    cs = [c for c in chars(text) if not c.startswith("{")]
    return list(zip(cs, cs[1:]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=int, default=6)
    ap.add_argument("--pairs", type=float, default=0.6, help="share of char pairs also seen in table text")
    ap.add_argument("--out", default=str(ROOT / "work" / "re" / "textscan.tsv"))
    a = ap.parse_args()
    t = Table.load(ROOT / "tbl" / "jp.tbl")
    z = (ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc").read_bytes()
    covered = bytearray(len(z))
    known = set()
    for s, e in table_spans(z, t):
        covered[s:e] = b"\x01" * (e - s)
        known.update(bigrams(t.decode(z, s, length=e - s)[0]))
    covered[TABLE:TABLE + 3 * COUNT] = b"\x01" * (3 * COUNT)
    out, pos = [], 0
    while pos < len(z):
        if covered[pos]:
            pos += 1
            continue
        # grow a run of plausible text bytes: glyphs 07-FF, kanji pairs 01-05 xx, controls 00 01-19
        end, chars, good = pos, 0, 0
        while end < len(z) and not covered[end]:
            b = z[end]
            if b == 0:
                if end + 1 < len(z) and z[end + 1] <= 0x19:
                    end += 2
                    if z[end - 1] == 0:
                        break
                    continue
                break
            if 1 <= b <= 5:
                end += 2
                chars += 1
                good += 1
                continue
            if b == 6:
                break
            end += 1
            chars += 1
            good += 0x07 <= b <= 0x85 or 0x87 <= b <= 0xD6
        if chars >= a.min and good >= 0.8 * chars:
            try:
                text = t.decode(z, pos, length=end - pos)[0]
            except Exception:
                text = ""
            bg = bigrams(text)
            share = sum(p in known for p in bg) / len(bg) if bg else 0
            if len(KANA.findall(text)) >= a.min and share >= a.pairs:
                out.append(f"{pos:06X}\t${0xC0 + (pos >> 16):02X}:{pos & 0xFFFF:04X}\t{end - pos}\t{text}")
        pos = max(end, pos + 1)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(a.out, len(out), "runs")


if __name__ == "__main__":
    main()
