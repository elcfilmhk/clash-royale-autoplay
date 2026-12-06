"""Combine frame tower/elixir timelines with the log's deploy stream.

Outputs, per match:
  - elixir distribution (share of time >= 8.5 / >= 9.5)
  - idle-rich windows (>=8 elixir and no deploy for >= 8 s)
  - every burst of damage on one of OUR princess towers: time, elixir on the frame,
    seconds since our last deploy, and the HP fraction lost
"""
import csv
import glob
import os
import re
import statistics
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.dirname(os.path.abspath(__file__))

PAT_TS = re.compile(r"^(\d{10}\.\d{3})\s+(.*)$")
PAT_DECIDE = re.compile(r"t=\s*([\d.]+)s\s+(\w[\w \-.]*?)\s*(?:\(elixir [\d.]+, their units (\d+)\))?\s*->\s*(\S+) \((\d+)\) @\((\d+), (\d+)\)")
PAT_MATCH = re.compile(r"=== match (\d+)")

# frame dir -> (log file, match number)
MAP = {
    "080015": ("runs/ladder5-0759.log", 1),
    "080406": ("runs/ladder5-0759.log", 2),
    "080728": ("runs/ladder5-0759.log", 3),
    "081235": ("runs/ladder5-0759.log", 4),
    "081558": ("runs/ladder5-0759.log", 5),
    "233834": ("runs/v76-2338.log", 1),
    "234244": ("runs/v76b-2342.log", 1),
    "234625": ("runs/v76c-2345.log", 1),
    "231637": ("runs/game2-2312.log", 1),
}


def deploys(log, n):
    ms, cur, idx = [], None, 0
    for raw in open(os.path.join(BASE, log), encoding="utf-8", errors="replace"):
        m = PAT_TS.match(raw.rstrip())
        if not m:
            continue
        txt = m.group(2)
        if PAT_MATCH.search(txt):
            idx += 1
            cur = []
            ms.append(cur)
            continue
        if cur is None:
            continue
        d = PAT_DECIDE.search(txt)
        if d:
            cur.append({"t": float(d.group(1)), "reason": d.group(2).strip(),
                        "their_units": int(d.group(3)) if d.group(3) else None,
                        "card": d.group(4), "cost": int(d.group(5)),
                        "aim": (int(d.group(6)), int(d.group(7)))})
    return ms[min(n, len(ms)) - 1]


def load(tag):
    return list(csv.DictReader(open(os.path.join(OUT, f"tower-ts-{tag}.csv"))))


def main():
    for tag, (log, n) in MAP.items():
        rows = load(tag)
        dep = deploys(log, n)
        N = len(rows)
        dur = dep[-1]["t"] if dep else N
        step = dur / max(1, N - 1)
        el = [float(r["elixir"]) for r in rows if r["elixir"]]
        dep_t = [d["t"] for d in dep]
        rich = 0
        for i, r in enumerate(rows):
            if not r["elixir"]:
                continue
            t = i * step
            last = max([x for x in dep_t if x <= t], default=-99)
            if float(r["elixir"]) >= 8.0 and t - last >= 8.0 and t > 20:
                rich += 1
        print(f"\n== {tag}  ({log} m{n})  frames {N}, ~{dur:.0f}s, {len(dep)} deploys")
        print(f"   elixir share: >=8.5 {100*sum(1 for e in el if e >= 8.5)/len(el):4.0f}%   "
              f">=9.5 {100*sum(1 for e in el if e >= 9.5)/len(el):4.0f}%   median {statistics.median(el):.2f}")
        print(f"   idle-rich seconds (e>=8, >=8s since last deploy, t>20): {rich} "
              f"({100*rich/max(1,N):.0f}% of frames)")
        # damage bursts on our towers
        for side in ("ourL", "ourR"):
            prev = 83.0
            for i, r in enumerate(rows):
                v = float(r[side])
                if v > prev + 12:      # occlusion spike, not healing
                    prev = v
                    continue
                if prev - v >= 15:
                    t = i * step
                    last = max([x for x in dep_t if x <= t], default=-99)
                    nxt = min([x for x in dep_t if x >= t], default=-1)
                    e = r["elixir"]
                    print(f"   {side} -{prev-v:4.0f}px at t={t:5.1f}s  elixir={e:>5}  "
                          f"last deploy {t-last:5.1f}s ago  next {nxt-t if nxt>=0 else -1:5.1f}s later")
                prev = max(v, prev - 40)


if __name__ == "__main__":
    main()
