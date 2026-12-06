"""Do deploys ever support each other? Opening burn? Elixir per crown."""
import os
import re
import statistics
import sys
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAT_TS = re.compile(r"^(\d{10}\.\d{3})\s+(.*)$")
PAT_DECIDE = re.compile(r"t=\s*([\d.]+)s\s+(\w[\w \-.]*?)\s*(?:\(elixir [\d.]+, their units (\d+)\))?\s*->\s*(\S+) \((\d+)\) @\((\d+), (\d+)\) elixir_before=([\d.]+)")
PAT_MATCH = re.compile(r"=== match (\d+)")

FILES = ["runs/ladder5-0759.log", "runs/elix-0908.log", "runs/elix2-0915.log",
         "runs/v76-2338.log", "runs/v76b-2342.log", "runs/v76c-2345.log",
         "runs/final-2307.log", "runs/game2-2312.log"]
CROWNS = {  # match index within file -> (ours, theirs, result)
    ("ladder5-0759.log", 1): (3, 1, "W"), ("ladder5-0759.log", 2): (0, 1, "L"),
    ("ladder5-0759.log", 3): (1, 3, "L"), ("ladder5-0759.log", 4): (0, 1, "L"),
    ("ladder5-0759.log", 5): (1, 2, "L"),
    ("elix-0908.log", 1): (0, 2, "L"), ("elix-0908.log", 2): (0, 1, "L"),
    ("elix2-0915.log", 1): (0, 2, "L"),
    ("v76-2338.log", 1): (3, 0, "W"), ("v76b-2342.log", 1): (1, 0, "W"),
    ("v76c-2345.log", 1): (3, 2, "W"),
}


def matches(path):
    out, cur, idx = {}, None, 0
    for raw in open(os.path.join(BASE, path), encoding="utf-8", errors="replace"):
        m = PAT_TS.match(raw.rstrip())
        if not m:
            continue
        txt = m.group(2)
        if PAT_MATCH.search(txt):
            idx += 1
            cur = []
            out[idx] = cur
            continue
        if cur is None:
            continue
        d = PAT_DECIDE.search(txt)
        if d:
            cur.append({"t": float(d.group(1)), "reason": d.group(2).strip(),
                        "their_units": int(d.group(3)) if d.group(3) else None,
                        "card": d.group(4), "cost": int(d.group(5)),
                        "aim": (int(d.group(6)), int(d.group(7))),
                        "elixir": float(d.group(8))})
    return out


def main():
    allm = []
    for f in FILES:
        if not os.path.exists(os.path.join(BASE, f)):
            continue
        for idx, dep in matches(f).items():
            if not dep:
                continue
            allm.append((os.path.basename(f), idx, dep))
    print(f"{'match':<28} {'crown':<6} {'dep':>3} {'elix':>5} {'e/crown':>7} "
          f"{'pair<3s':>7} {'pair<5s':>7} {'open25':>6} {'medgap':>6}")
    tot = Counter()
    for f, i, dep in allm:
        key = (f, i)
        ours, theirs, res = CROWNS.get(key, (None, None, "?"))
        spend = sum(d["cost"] for d in dep)
        pairs3 = pairs5 = 0
        for a, b in zip(dep, dep[1:]):
            dt = b["t"] - a["t"]
            dist = ((a["aim"][0] - b["aim"][0]) ** 2 + (a["aim"][1] - b["aim"][1]) ** 2) ** 0.5
            if dt <= 3.0 and dist <= 3 * 42:
                pairs3 += 1
            if dt <= 5.0 and dist <= 3 * 42:
                pairs5 += 1
        open25 = sum(d["cost"] for d in dep if d["t"] <= 25)
        gaps = [b["t"] - a["t"] for a, b in zip(dep, dep[1:])]
        ec = f"{spend/ours:.0f}" if ours else ("inf" if ours == 0 else "-")
        print(f"{f[:22]+':'+str(i):<28} {str(ours)+'-'+str(theirs):<6} {len(dep):>3} {spend:>5} "
              f"{ec:>7} {pairs3:>7} {pairs5:>7} {open25:>6} {statistics.median(gaps) if gaps else 0:>6.1f}")
        tot["n"] += 1
        tot["dep"] += len(dep)
        tot["pair3"] += pairs3
        tot["pair5"] += pairs5
        tot["spend"] += spend
        tot["crowns"] += ours or 0
        tot["conceded"] += theirs or 0
    print(f"\ntotal: {tot['n']} matches, {tot['dep']} deploys, {tot['spend']} elixir, "
          f"{tot['crowns']} crowns scored, {tot['conceded']} conceded")
    print(f"paired deploys: {tot['pair3']} within 3s ({100*tot['pair3']/tot['dep']:.0f}%), "
          f"{tot['pair5']} within 5s ({100*tot['pair5']/tot['dep']:.0f}%)")
    print(f"elixir per crown: {tot['spend']/max(1,tot['crowns']):.1f}")


if __name__ == "__main__":
    main()
