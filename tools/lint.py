"""Text lint over every translated segment: encodable, splices match, fits its box (tools/textfit.py).
Run by tools/check.py (pre-commit). Exit 1 on any problem."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import textfit  # noqa: E402


def splices(s):
    return re.findall(r"\{(c0[56])\}", s)


def term_problems(jp, en, rules):
    """Period/terminology rules from tools/terms.json (reasons in docs/style-reference.md)."""
    out = [f"term: '{m.group(0)}' ({why})" for rx, why in rules["banned"].items() for m in [re.search(rx, en, re.I)] if m]
    out += [f"term: JP has {k}, English needs one of {opts}" for k, opts in rules["require"].items()
            if k in jp and not any(re.search(o, en, re.I) for o in opts)]
    return out


def main():
    rules = json.loads((ROOT / "tools" / "terms.json").read_text(encoding="utf-8"))
    allow = set(rules.get("allow", []))
    bad = n = 0
    for f in sorted((ROOT / "script").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        prof, _ = textfit.profile(d["table"], d["kind"], d["segments"])
        for s in d["segments"]:
            if not s.get("en"):
                continue
            n += 1
            probs = []
            if splices(s["en"]) != splices(s["jp"]):
                probs.append("splices differ from JP")
            if s["id"] not in allow:
                probs += term_problems(s["jp"], s["en"], rules)
            try:
                text, p = textfit.fit_segment(s, prof)
                probs += p
                textfit.table().encode(text)
            except ValueError as e:
                probs.append(str(e))
            for p in probs:
                bad += 1
                print(f"{d['table']} {s['id']}: {p}")
    print(f"lint: {n} translated segments, {bad} problems")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
