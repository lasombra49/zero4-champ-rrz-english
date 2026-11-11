"""Text lint over every translated segment in script/ (run by tools/check.py, the pre-commit check). Exit 1 on any
problem. Box widths are not checked yet: that needs the English font and box sizes (engine spike, phase 5).

Checks per segment with English:
- no Japanese left in the English (kana, kanji, full-width forms), and no {kNNN} placeholders;
- the control codes the game acts on are kept, in the same order: {hero} {num} {num32} {snum} {sub58} {subtab}
  (inserted text), {page} {page7} {next} {wait} {endwait} {end} (page flow) and {nowait} (menu prompt);
- period/terminology rules from tools/terms.json (reasons in docs/style-reference.md).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEEP = ("hero", "num", "num32", "snum", "sub58", "subtab", "page", "page7", "next", "wait", "endwait", "end", "nowait")
JAPANESE = re.compile(r"[　-ヿ一-鿿＀-￯]")


def kept(s):
    return [t for t in re.findall(r"\{(\w+)\}", s) if t in KEEP]


def term_problems(jp, en, rules):
    out = [f"term: '{m.group(0)}' ({why})" for rx, why in rules["banned"].items() for m in [re.search(rx, en, re.I)] if m]
    out += [f"term: JP has {k}, English needs one of {opts}" for k, opts in rules["require"].items()
            if k in jp and not any(re.search(o, en, re.I) for o in opts)]
    return out


def problems(seg, rules):
    jp, en = seg["jp"], seg["en"]
    out = []
    if JAPANESE.search(en):
        out.append(f"Japanese left: {JAPANESE.findall(en)[:5]}")
    if re.search(r"\{k(?!102\})[0-9A-F]{3}\}", en):      # k102: a circled mark, not kanji (docs/re/text.md)
        out.append("kanji placeholder {kNNN} in English")
    if kept(jp) != kept(en):
        out.append(f"control codes differ: jp {kept(jp)} en {kept(en)}")
    if seg["id"] not in rules.get("allow", []):
        out += term_problems(jp, en, rules)
    try:                                   # a page that outgrows its box gets an extra wait from the build
        import textfit
        w = textfit.wrap(seg["id"], en)
        if len(re.findall(r"\{(?:next|page)\}", w)) > len(re.findall(r"\{(?:next|page|p)\}", en)):
            out.append("overflow: a page needs more lines than the box (shorten it or add {p})")
        import boxes                       # a choice prompt (menus never split) that outgrows the box
        lim = boxes.limits(seg["id"])
        jp_last = re.split(r"\{(?:next|page)\}", jp)[-1]
        if lim and "{nowait}" in w:
            pg = [p for p in re.split(r"\{(?:next|page)\}", w) if "{nowait}" in p][-1]
            n = len(re.split(r"\{br(?:24)?\}", pg))
            if n > lim[2] and n > len(re.split(r"\{br(?:24)?\}", jp_last)):
                out.append(f"prompt: the question wraps, so the choice page has {n} lines (box {lim[2]})")
    except ValueError as e:
        out.append(f"width: {e}")
    return out


def main():
    rules = json.loads((ROOT / "tools" / "terms.json").read_text(encoding="utf-8"))
    bad = n = 0
    for f in sorted((ROOT / "script").glob("*.json")):
        for seg in json.loads(f.read_text(encoding="utf-8"))["segments"]:
            if not seg.get("en"):
                continue
            n += 1
            for p in problems(seg, rules):
                print(f"{f.stem} {seg['id']}: {p}")
                bad += 1
    print(f"lint: {n} translated segments, {bad} problems")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
