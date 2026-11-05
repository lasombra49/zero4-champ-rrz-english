"""RR-Z event-script walker (VM $D0:8492, docs/re/events.md): follows every script reachable from the roots and
lists each message the scripts show, with the script start ("scene") that leads to it.

    python3 -X utf8 tools/re/evdis.py stats            coverage of message opcodes in banks $EF / $E7
    python3 -X utf8 tools/re/evdis.py scenes [--json]  scene starts -> messages (the warp list's source)
    python3 -X utf8 tools/re/evdis.py dis ADDR [N]      linear listing from a script address (e.g. EF03CA)
    python3 -X utf8 tools/re/evdis.py unknown          opcodes that stopped the walk, by count

Opcode lengths: handler analysis (tools/re/evops.py) checked against traces (work/oplen.txt); the special
cases are below. Opcodes are 16-bit words; lengths include the opcode word.
"""
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROM = ROOT / "rom" / "Zero 4 Champ RR-Z (Japan).sfc"
d = ROM.read_bytes()
off = lambda a: ((a >> 16) & 0x3F) << 16 | (a & 0xFFFF)
w16 = lambda a: struct.unpack_from("<H", d, off(a))[0]

# length in bytes (incl. opcode) for straight-line ops; from tools/re/evops.py "sty" rows + traces
LEN = {}
for line in (ROOT / "tools" / "re" / "evops.txt").read_text().splitlines():
    op, _h, args, how = line.split()[0], line.split()[1], int(line.split("=")[1].split()[0]), line.split()[-1]
    if how == "sty":
        LEN[int(op, 16)] = 2 + args
# conditional jumps: (length, offset of the target word); fall through otherwise
COND = {0x7A: 6, 0x7C: 8, 0x7E: 8, 0x84: 8, 0x8E: 8, 0xD2: 8, 0xDA: 6, 0xE6: 6, 0xEA: 8, 0xFC: 6,
        0x10C: 6, 0x114: 8, 0x11C: 8, 0xAC: 6, 0xAE: 6, 0xB4: 6, 0xB6: 6, 0xBE: 6, 0xC0: 6, 0xB8: 4,
        0x10A: 6, 0xD4: 8}
LEN.update({0x00: 2, 0x1E: 8, 0x26: 2, 0x2A: 10, 0x50: 6, 0x52: 4, 0x80: 4, 0xA4: 6, 0xA6: 6, 0xC2: 2, 0x6E: 6})
MSG = {0x50: 0, 0x80: 0}          # opcode -> index of the message word (after the opcode)
END = {0x02, 0x04, 0xA0, 0xC8}    # goto, return, indirect goto, goto-like (C8 target n)
CALL = {0x82}                     # gosub w
MENU = {0x44, 0x5E}               # n, n x (x, y, w, target), cancel target ($FFFF = none)


def ops_at(a):
    op = w16(a)
    return op


KIND = defaultdict(set)   # label -> how it is reached: root call menu switch goto cond (filled by walk)


class _Labels(set):
    kind = "goto"

    def add(self, t):
        KIND[t].add(self.kind)
        super().add(t)


def walk(roots):
    """Return (visited op addresses -> op, message refs [(addr, msg id)], label set, unknown Counter)."""
    seen, msgs, unknown = {}, [], Counter()
    labels = _Labels()
    for r in roots:
        KIND[r].add("root"); set.add(labels, r)
    work = list(roots)
    while work:
        a = work.pop()
        bank = a & 0xFF0000
        while True:
            if a in seen:
                break
            op = w16(a)
            if op & 1 or op > 0x130:
                unknown[("bad", op)] += 1
                break
            seen[a] = op
            nxt = lambda n: bank | ((a + n) & 0xFFFF)
            if op in MSG:
                x = w16(nxt(2))
                if x % 3 == 0:
                    msgs.append((a, x // 3))
            if op == 0x32 and w16(nxt(2)) == 0x1F06:     # set $1F06: the script yields / ends here
                break
            if op in END:
                if op in (0x02, 0xC8):
                    labels.kind = "goto"
                    t = bank | w16(nxt(2)); labels.add(t); work.append(t)
                break
            if op in CALL:
                labels.kind = "call"
                t = bank | w16(nxt(2)); labels.add(t); work.append(t)
                a = nxt(4); continue
            if op in COND:
                labels.kind = "cond"
                n = COND[op]
                t = bank | w16(nxt(n - 2)); labels.add(t); work.append(t)
                a = nxt(n); continue
            labels.kind = "menu" if op in MENU else "switch"
            if op == 0xC4:                       # switch [addr] n: n targets, then falls through
                n = w16(nxt(4))
                for i in range(min(n, 64)):
                    t = bank | w16(nxt(6 + 2 * i)); labels.add(t); work.append(t)
                a = nxt(6 + 2 * n); continue
            if op in (0x24, 0x4E):               # jump table up to the lowest target (24: [addr] first)
                p = nxt(4 if op == 0x24 else 2); targets = []
                lo = 0x10000
                while (p & 0xFFFF) < lo and len(targets) < 64:
                    t = w16(p)
                    if t & 1 or t <= (a & 0xFFFF):
                        break
                    targets.append(t); lo = min(lo, t); p = bank | ((p + 2) & 0xFFFF)
                for t in targets:
                    labels.add(bank | t); work.append(bank | t)
                break
            if op in MENU:                       # choice menu: n, n x (x, y, w, target), cancel target
                n = w16(nxt(2)) & 0x3FFF
                ts = [w16(nxt(4 + 8 * i + 6)) for i in range(n)] + [w16(nxt(4 + 8 * n))]
                for t in ts:
                    if t != 0xFFFF:
                        labels.add(bank | t); work.append(bank | t)
                break
            if op in LEN:
                a = nxt(LEN[op]); continue
            unknown[op] += 1
            break
    return seen, msgs, labels, unknown


def roots():
    r = [0xEF0000, 0xEF0014]
    r += [0xEF0000 | w16(0xEF002C + 2 * i) for i in range(19)]
    for i in range(112):                         # event table used by op 00 (native code picks the index)
        t = w16(0xEF463A + 2 * i)
        if t >= 0x4600:
            r.append(0xEF0000 | t)
    r += [0xE70000 | w16(0xD1F08C + 2 * i) for i in range(15)]   # mini stories
    return r


def all_msg_ops():
    out = []
    for bank in (0xEF0000, 0xE70000):
        for o in range(0, 0x10000 - 4, 2):
            a = bank | o
            if w16(a) == 0x50 and w16(a + 2) % 3 == 0 and w16(a + 2) // 3 < 4510:
                out.append(a)
    return out


ENTRY = {"root", "call", "menu", "switch"}


def scenes():
    """Scene start (an entry label: root, gosub, menu or switch target) -> message ids, by address order."""
    seen, msgs, labels, _ = walk(roots())
    starts = sorted(t for t in labels if KIND[t] & ENTRY)
    import bisect
    out = defaultdict(list)
    for a, m in sorted(msgs):
        i = bisect.bisect_right(starts, a) - 1
        out[starts[i]].append(m)
    return out


FLAGTAB = {0xAC: (0xE156F2, True), 0xAE: (0xE156F2, False), 0xB4: (0xE163EA, True), 0xB6: (0xE163EA, False),
           0xBE: (0xD1C91A, True), 0xC0: (0xD1C91A, False)}   # op -> (bit table, jump taken when set)


def flag_bit(table, n):
    """Story flag n of a bit table -> (address in bank $B0, mask)."""
    return 0xB00000 | w16(table + 4 * n), w16(table + 4 * n + 2)


def succ(a):
    """Successors of the op at a within a scene: [(address, condition)]; condition = (op, a, taken) or None.
    Calls (82) are stepped over; menus and jump tables give every target (the player picks)."""
    bank = a & 0xFF0000
    nxt = lambda n: bank | ((a + n) & 0xFFFF)
    op = w16(a)
    if op & 1 or op > 0x130 or op in (0x04, 0xA0) or (op == 0x32 and w16(nxt(2)) == 0x1F06):
        return []
    if op in (0x02, 0xC8):
        return [(bank | w16(nxt(2)), None)]
    if op in CALL:
        return [(nxt(4), None), (bank | w16(nxt(2)), None)]
    if op in COND:
        n = COND[op]
        return [(bank | w16(nxt(n - 2)), (op, a, True)), (nxt(n), (op, a, False))]
    if op == 0xC4:
        n = w16(nxt(4))
        return [(bank | w16(nxt(6 + 2 * i)), None) for i in range(min(n, 64))] + [(nxt(6 + 2 * n), None)]
    if op in (0x24, 0x4E):
        p = nxt(4 if op == 0x24 else 2); out = []; lo = 0x10000
        while (p & 0xFFFF) < lo and len(out) < 64:
            t = w16(p)
            if t & 1 or t <= (a & 0xFFFF):
                break
            out.append((bank | t, None)); lo = min(lo, t); p = bank | ((p + 2) & 0xFFFF)
        return out
    if op in MENU:
        n = w16(nxt(2)) & 0x3FFF
        ts = [w16(nxt(4 + 8 * i + 6)) for i in range(n)] + [w16(nxt(4 + 8 * n))]
        return [(bank | t, None) for t in ts if t != 0xFFFF]
    if op in LEN:
        return [(nxt(LEN[op]), None)]
    return []


_PRED = None


def entry_for(target):
    """Nearest entry label (root / gosub / menu / switch target) that reaches the op at target, walking the
    branch graph backwards (calls are not followed back: a gosub target is itself an entry)."""
    global _PRED
    seen, _, labels, _ = walk(roots())
    if _PRED is None:
        _PRED = defaultdict(list)
        for a in seen:
            for b, c in succ(a):
                if not (w16(a) in CALL and b != ((a & 0xFF0000) | ((a + 4) & 0xFFFF))):
                    _PRED[b].append(a)
    entries = {t for t in labels if KIND[t] & ENTRY}
    from collections import deque
    q, got = deque([target]), {target}
    while q:
        a = q.popleft()
        if a in entries:
            return a
        for p in _PRED[a]:
            if p not in got:
                got.add(p); q.append(p)
    return None


def pokes_for(entry, target, limit=20000):
    """Shortest path entry -> target through the script; return the RAM writes its branches need as a list of
    (addr, value, mask) (byte writes; flags as bits, 84 word compares as both bytes), or None if unreachable.
    Branches the solver can't satisfy (other compares) are avoided when possible: they cost more."""
    import heapq
    q = [(0, entry, ())]
    best = {entry: 0}
    while q:
        cost, a, conds = heapq.heappop(q)
        if a == target:
            out = []
            for op, at, taken in conds:
                if op in FLAGTAB:
                    tab, when_set = FLAGTAB[op]
                    addr, mask = flag_bit(tab, w16(at + 2))
                    want = taken == when_set
                    for k in (0, 1):
                        mb = (mask >> (8 * k)) & 0xFF
                        if mb:
                            out.append((addr + k, mb if want else 0, mb))
                elif op == 0x84 and taken:
                    addr, v = w16(at + 2), w16(at + 4)
                    addr = (0xB00000 | addr) if addr >= 0x6000 else (0x7E0000 | addr)
                    out += [(addr, v & 0xFF, 0xFF), (addr + 1, v >> 8, 0xFF)]
            return out
        if cost > limit:
            break
        for b, c in succ(a):
            step = 1
            if c and c[0] not in FLAGTAB and not (c[0] == 0x84 and c[2]):
                step = 50              # a branch we can't force: prefer paths without it
            nc = cost + step
            if nc < best.get(b, 1 << 30):
                best[b] = nc
                heapq.heappush(q, (nc, b, conds + ((c,) if c else ())))
    return None


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stats"
    if cmd == "stats":
        seen, msgs, labels, unk = walk(roots())
        allm = all_msg_ops()
        got = {a for a, _ in msgs}
        print(f"ops walked {len(seen)}, labels {len(labels)}, message ops reached {len(got & set(allm))}"
              f" of {len(allm)} (scan), distinct messages {len({m for _, m in msgs})}")
        print("stopped on:", unk.most_common(12))
    elif cmd == "unknown":
        print(walk(roots())[3].most_common())
    elif cmd == "dis":
        a = int(sys.argv[2], 16); n = int(sys.argv[3]) if len(sys.argv) > 3 else 30
        for _ in range(n):
            op = w16(a); ln = COND.get(op) or LEN.get(op) or 2
            print(f"{a:06X}  {op:04X}  " + " ".join(f"{w16(a + i):04X}" for i in range(2, ln, 2)))
            a += ln
    elif cmd == "scenes":
        sc = scenes()
        if "--json" in sys.argv:
            print(json.dumps({f"{k:06X}": v for k, v in sc.items()}))
        else:
            for k, v in sc.items():
                print(f"{k:06X} {len(v):4d} msgs  first {v[0]}")
