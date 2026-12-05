"""Per-push outcome: did their towers lose any HP in the 25 s after a deploy?"""
import csv
import os
import re
import statistics

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.dirname(os.path.abspath(__file__))
PAT_TS = re.compile(r"^(\d{10}\.\d{3})\s+(.*)$")
PAT_DECIDE = re.compile(r"t=\s*([\d.]+)s\s+(\w[\w \-.]*?)\s*(?:\(elixir [\d.]+, their units (\d+)\))?\s*->\s*(\S+) \((\d+)\)")
PAT_MATCH = re.compile(r"=== match (\d+)")

MAP = {"080015": ("runs/ladder5-0759.log", 1), "080406": ("runs/ladder5-0759.log", 2),
       "080728": ("runs/ladder5-0759.log", 3), "081235": ("runs/ladder5-0759.log", 4),
       "081558": ("runs/ladder5-0759.log", 5), "233834": ("runs/v76-2338.log", 1),
       "234244": ("runs/v76b-2342.log", 1), "234625": ("runs/v76c-2345.log", 1)}


def deploys(log, n):
    out, cur, idx = [], None, 0
    for raw in open(os.path.join(BASE, log), encoding="utf-8", errors="replace"):
        m = PAT_TS.match(raw.rstrip())
        if not m:
            continue
        txt = m.group(2)
        if PAT_MATCH.search(txt):
            idx += 1
            cur = []
            if idx == n:
                out = cur
            continue
        if cur is None:
            continue
        d = PAT_DECIDE.search(txt)
        if d:
            cur.append({"t": float(d.group(1)), "card": d.group(4), "reason": d.group(2).strip(),
                        "cost": int(d.group(5))})
    return out


def main():
    tot = {"push": 0, "push_dmg": 0, "cyc": 0, "cyc_dmg": 0}
    for tag, (log, n) in MAP.items():
        rows = list(csv.DictReader(open(os.path.join(OUT, f"tower-ts-{tag}.csv"), encoding="utf-8-sig")))
        dep = deploys(log, n)
        N = len(rows)
        dur = dep[-1]["t"] if dep else N
        step = dur / max(1, N - 1)
        hp = [(83 - float(r["theirL"])) + (98 - float(r["theirR"])) for r in rows]
        print(f"\n{tag}: {len(dep)} deploys")
        for d in dep:
            i0 = int(d["t"] / step)
            i1 = min(N - 1, int((d["t"] + 25) / step))
            if i0 >= N - 1:
                continue
            dmg = max(0, max(hp[max(0, i0 - 1):i1]) - hp[i0])
            kind = "PUSH" if d["reason"].startswith("PUSH") else "cyc"
            got = dmg > 15
            tot["push" if kind == "PUSH" else "cyc"] += 1
            tot["push_dmg" if kind == "PUSH" else "cyc_dmg"] += got
            if kind == "PUSH" or dmg:
                print(f"   t={d['t']:5.1f} {kind:<4} {d['card']:<13} cost {d['cost']}  "
                      f"tower-damage in next 25s {dmg:5.0f}px  {'HIT' if got else 'no damage'}")
    for k in ("push", "cyc"):
        n, d = tot[k], tot[k + "_dmg"]
        print(f"\n{k}: {n} deploys, {d} produced tower damage within 25 s ({100*d/max(1,n):.0f}%)")


if __name__ == "__main__":
    main()
