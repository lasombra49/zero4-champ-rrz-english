"""Wrap authored English to the segment's measured text box (tools/boxes.json, docs/re/text.md "Width gate").

Authored English (script/*.json `en`): words, splices ({hero} {num} ...), {br} forced line break, {p} or {next}
page break, ending with the Japanese segment's trailing codes (e.g. {next}{end}). wrap() returns the text the
build encodes: lines broken at spaces to the box's pixel width, pages of at most the box's line count joined
with {next}. A paragraph never ends on a one-word line when the word can move down (balance).

    python3 -X utf8 tools/textfit.py SEGID "English text"     prints the wrapped lines with widths
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
import boxes  # noqa: E402

TAIL = re.compile(r"(?:\{[a-z0-9]+\})+$")
SPLICE_PX = {"{hero}": 42, "{num}": 28, "{num32}": 49, "{snum}": 35, "{sub58}": 96,   # names: 6 letters
             "{sp4}": 4, "{sp6}": 6, "{ball}": 12}           # {ball}: drawn kanji slot (tools/mkfont.py)
# {sub58} is a car name in these (widest: "Funny Car", 56 px); elsewhere an item or enemy name (96 px reserve)
SUB58_CAR = {"0ED9B1", "0E023D"}
_SUB58 = [96]
XTOK = re.compile(r"\{x:(\d+)\}")
FW = "　"            # full-width space, code 86: 8 px
# boxes that keep ARROW_PX free on a line that waits (empty: the white frame bar this was meant for turned out
# to be the colour-attribute columns, fixed in asm/vwf.asm vwf_attrcol)
ARROW_BOXES = set()
ARROW_PX = 7


def expand_x(line):
    """{x:N} = pad with the game's own spacing (8 px full-width space, {sp6}, {sp4}) until the pen is at N px
    from the line start: places choice labels under the menu cursor positions (the Japanese uses spaces)."""
    while True:
        m = XTOK.search(line)
        if not m:
            return line
        pen = width(line[:m.start()].split("{brhalf}")[-1])     # {brhalf} starts a new (half-step) line
        pad, fill = int(m.group(1)) - pen, ""
        while pad >= 8:
            fill += FW; pad -= 8
        if pad >= 6:
            fill += "{sp6}"; pad -= 6
        elif pad >= 4:
            fill += "{sp4}"; pad -= 4
        line = line[:m.start()] + fill + line[m.end():]


def is_menu(par):
    return bool(XTOK.search(par)) or "{nowait}" in par or "{col" in par.replace("{col00}", "")
_T = {}


def _tables():
    if not _T:
        import build
        _T["tab"] = build.en_table()            # regenerates build/vwf_tables.asm with the font
        t = (ROOT / "build" / "vwf_tables.asm").read_text().split("vwf_adv:")[1]
        _T["adv"] = [int(x, 16) for x in re.findall(r"\$([0-9A-Fa-f]{2})", t)]
    return _T["tab"], _T["adv"]


def width(s):
    tab, adv = _tables()
    px = 0
    for part in re.split(r"(\{[a-z0-9]+\})", s):
        if not part:
            continue
        if part.startswith("{"):
            px += _SUB58[0] if part == "{sub58}" else SPLICE_PX.get(part, 0)
            continue
        for b in tab.encode(part):
            px += adv[b] if b >= 7 else 0
    return px


def _lines(par, maxw):
    words, out, cur = par.split(" "), [], ""
    for w in words:
        t = f"{cur} {w}" if cur else w
        if cur and width(t) > maxw:
            out.append(cur); cur = w
        else:
            cur = t
    if cur:
        out.append(cur)
    if len(out) >= 3:                     # 3+ lines: same count, breaks chosen so no line is left short
        return _balanced(words, len(out), maxw) or out
    if len(out) == 2 and " " not in out[-1] and " " in out[-2]:          # balance a one-word last line
        head, last = out[-2].rsplit(" ", 1)
        if width(f"{last} {out[-1]}") <= maxw:
            out[-2:] = [head, f"{last} {out[-1]}"]
    return out


def _balanced(words, n, maxw):
    """Split words into exactly n lines <= maxw, minimising the summed squared slack (the last line counts
    half), so a wrapped paragraph doesn't end on a stub or leave a short line in the middle."""
    W = len(words)
    seg = lambda i, j: width(" ".join(words[i:j]))
    INF = float("inf")
    best = [[INF] * (W + 1) for _ in range(n + 1)]
    back = [[0] * (W + 1) for _ in range(n + 1)]
    best[0][0] = 0
    for k in range(1, n + 1):
        for j in range(1, W + 1):
            for i in range(j - 1, -1, -1):
                w = seg(i, j)
                if w > maxw:
                    break
                if best[k - 1][i] == INF:
                    continue
                c = best[k - 1][i] + (maxw - w) ** 2 * (0.5 if k == n else 1)
                if c < best[k][j]:
                    best[k][j], back[k][j] = c, i
    if best[n][W] == INF:
        return None
    out, j = [], W
    for k in range(n, 0, -1):
        i = back[k][j]
        out.append(" ".join(words[i:j])); j = i
    return out[::-1]


def _reflow(pars, maxw):
    """An authored {br} line too wide for the box wraps on its own and leaves a ragged page ("her / kind
    parents / would say yes"): join it with its neighbouring prose lines and wrap them together. Lines that fit
    keep their authored breaks; menu lines, empty lines and speaker labels ("{hero}:") stay put."""
    def plain(p):
        return p.strip() and not is_menu(p) and not p.rstrip().endswith(":") and "{" not in p.replace(
            "{hero}", "").replace("{num}", "")
    out, i = [], 0
    while i < len(pars):
        if not plain(pars[i]):
            out.append(pars[i]); i += 1; continue
        j = i
        while j < len(pars) and plain(pars[j]):
            j += 1
        run = pars[i:j]
        if len(run) > 1 and any(width(p.strip()) > maxw for p in run):
            merged = " ".join(p.strip() for p in run)
            old = [ln for p in run for ln in _lines(p.strip(), maxw)]
            new = _lines(merged, maxw)
            # fewer lines, or as many with no short line left in the middle of the page
            short = lambda ls: min(width(ln) for ln in ls[:-1]) if len(ls) > 1 else maxw
            if len(new) < len(old) or (len(new) == len(old) and short(new) > short(old)):
                run = [merged]
        out += run
        i = j
    return out


def wrap(sid, en):
    """Authored English -> encoded form with {br}/{next}; raises ValueError when a word can't fit."""
    lim = boxes.limits(sid)
    _SUB58[0] = 56 if sid in SUB58_CAR else SPLICE_PX["{sub58}"]
    tail = TAIL.search(en)
    tail = tail.group(0) if tail else ""
    body = en[:len(en) - len(tail)] if tail else en
    # a trailing {next} before {end} belongs to the tail; strip a final page break of the body
    if lim is None:                                 # unmeasured RPG window: keep as authored, place {x:N}
        return "{br}".join(expand_x(p) if XTOK.search(p) else p for p in body.split("{br}")) + tail
    name, maxw, maxl = lim
    prose = name == "mini_prose"                     # mini stories: lines are {br24} (+24 px), not {br}
    if prose:
        body = body.replace("{br24}", "{br}")
    pages, seps = [], []
    parts = re.split(r"(\{p\}|\{next\}|\{page\})", body)
    for k in range(1, len(parts), 2):        # keep the author's break code: {page} stays {page}
        # {next} does not clear the mini-story box (text overprints): there a page is wait + {clear15}
        # (no second wait when the author's text already ends in {wait}: write "{wait}{p}" at a paragraph end)
        if parts[k] == "{p}" and prose:
            seps.append("{clear15}" if parts[k - 1].endswith("{wait}") else "{wait}{clear15}")
        else:
            seps.append("{next}" if parts[k] == "{p}" else parts[k])
    for pi, page in enumerate(parts[0::2]):
        lines = []
        for par in (page.split("{br}") if prose else _reflow(page.split("{br}"), maxw)):
            if is_menu(par):
                ls = [expand_x(par)]          # choice line: placed, never wrapped
                if width(ls[0]) > maxw:
                    raise ValueError(f"{sid}: menu line '{par}' is {width(ls[0])} px, box {maxw} px")
            else:
                ls = _lines(par.strip(), maxw) if par.strip() else [""]
            for ln in ls:
                if width(ln) > maxw:
                    raise ValueError(f"{sid}: '{ln}' is {width(ln)} px, box {maxw} px")
            lines += ls
        if any(is_menu(par) for par in page.split("{br}")):
            chunk = ["{br}".join(lines)]          # a page with a menu is never split (lists outgrow the box)
        else:
            if name in ARROW_BOXES:               # leave room for the prompt arrow after a waiting line
                last_waits = (seps[pi] in ("{next}", "{page}", "{page7}") if pi < len(seps)
                              else bool(re.match(r"\{(next|page|page7|wait)\}", tail)))
                done = False
                while not done:
                    done = True
                    ends = {i for i in range(maxl - 1, len(lines), maxl)} | {i for i, ln in enumerate(lines)
                                                                             if ln.endswith("{wait}")}
                    if last_waits:
                        ends.add(len(lines) - 1)
                    for i in sorted(ends):
                        if width(lines[i]) > maxw - ARROW_PX and " " in lines[i]:
                            lines[i:i + 1] = lines[i].rsplit(" ", 1)
                            done = False
                            break
            chunk = ["{br}".join(lines[i:i + maxl]) for i in range(0, len(lines), maxl)]
        pages.append("{next}".join(chunk))        # overflow pages of one authored page: {next}
    out = pages[0]
    for sep, page in zip(seps, pages[1:]):
        out += sep + page
    return (out.replace("{br}", "{br24}") if prose else out) + tail


if __name__ == "__main__":
    sid, txt = sys.argv[1], sys.argv[2]
    w = wrap(sid, txt)
    print(boxes.limits(sid))
    for page in TAIL.sub("", w).split("{next}"):
        for ln in page.split("{br}"):
            print(f"{width(ln):4d}  {ln}")
        print("  --")
