"""Flag doubtful kanji readings in tbl/kanji.tsv by tokenizing their script contexts (kuromoji via tools/re/jptok.js).

    python -X utf8 tools/re/kanji_check.py KUROMOJI_DIR [--ctx 6] [--margin 1]

For every used kanji index, its reading and the matcher's top-5 alternatives (work/re/kanji_guess.tsv) are each put
into up to --ctx contexts; score = how many of them place the kanji inside a known multi-character word. A reading
is flagged when an alternative beats it by more than --margin. Review flags by eye (tools/re/kanji_ctx.py).
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mktbl import read_kanji  # noqa: E402
from tbl import Table  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kuromoji")
    ap.add_argument("--ctx", type=int, default=6)
    ap.add_argument("--margin", type=int, default=1)
    ap.add_argument("--zeros", action="store_true", help="also list readings that form no word in 3+ contexts")
    a = ap.parse_args()
    reading = read_kanji()
    alts = {}
    for line in (ROOT / "work" / "re" / "kanji_guess.tsv").read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        if len(f) > 3:
            alts[int(f[0], 16)] = [f[1]] + [x[0] for x in f[3].split()]
    # decode with every kanji as a placeholder token, so contexts can take any candidate
    lines = (ROOT / "tbl" / "jp.tbl").read_text(encoding="utf-8").splitlines()
    t = Table([re.sub(r"^([0-6][0-9A-F]{3})=.*", lambda m: f"{m[1]}=〔{int(m[1], 16) - 0x100:03X}〕", ln)
               if re.match(r"0[1-6][0-9A-F]{2}=", ln) else ln for ln in lines])
    z = (ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc").read_bytes()
    seen, ctx = set(), {}
    for i in range(0x0F4A41, 0x0F4A41 + 3 * 4510, 3):
        e = (z[i + 2] & 0x3F) << 16 | int.from_bytes(z[i:i + 2], "little")
        if e in seen:
            continue
        seen.add(e)
        s = t.decode(z, e, maxlen=4000)[0]
        s = re.sub(r"\{[^}]*\}", "。", s)
        for m in re.finditer(r"〔([0-9A-F]{3})〕", s):
            k = int(m[1], 16)
            if len(ctx.setdefault(k, [])) < a.ctx:
                ctx[k].append((s[:m.start()], s[m.end():]))

    def fill(text):  # other placeholders -> their current reading (or a neutral kanji-free mark)
        return re.sub(r"〔([0-9A-F]{3})〕", lambda m: reading.get(int(m[1], 16), "■"), text)

    jobs, queries = [], []
    for k, cs in sorted(ctx.items()):
        cands = []
        for c in [reading.get(k)] + alts.get(k, []):
            if c and c not in cands:
                cands.append(c)
        for c in cands:
            for pre, post in cs:
                pre, post = fill(pre)[-10:], fill(post)[:10]
                jobs.append((k, c, len(pre)))
                queries.append(pre + c + post)
    out = subprocess.run(["node", str(Path(__file__).with_name("jptok.js")), a.kuromoji],
                         input="\n".join(queries), capture_output=True, text=True, check=True).stdout.split("\n")
    score = {}
    for (k, c, pos), toks in zip(jobs, out):
        at, hit = 0, 0
        for tok in toks.split("|"):
            word = tok.rstrip("?")
            if at <= pos < at + len(word) and len(word) >= 2 and not tok.endswith("?"):
                hit = 1
            at += len(word)
        score.setdefault(k, {}).setdefault(c, 0)
        score[k][c] += hit
    flagged = 0
    for k in sorted(score):
        cur = reading.get(k)
        best = max(score[k].items(), key=lambda kv: kv[1])
        if cur is None or (best[0] != cur and best[1] > score[k].get(cur, 0) + a.margin):
            flagged += 1
            print(f"{k:03X} {cur or '-'}={score[k].get(cur, 0)}  best {best[0]}={best[1]}  " +
                  " ".join(f"{c}{n}" for c, n in score[k].items()))
    print(f"{flagged} flagged of {len(score)}", file=sys.stderr)
    if a.zeros:
        zs = [k for k in sorted(score) if reading.get(k) and len(ctx[k]) >= 3 and score[k].get(reading[k], 0) == 0]
        print("no-word readings (check in context):", " ".join(f"{k:03X}{reading[k]}" for k in zs))


if __name__ == "__main__":
    main()
