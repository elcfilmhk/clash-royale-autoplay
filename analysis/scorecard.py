"""Final scorecard: crowns, elixir per crown, silence budget, tower timings."""
import csv
import os
import re
import statistics

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.dirname(os.path.abspath(__file__))
PAT_TS = re.compile(r"^(\d{10}\.\d{3})\s+(.*)$")
PAT_DECIDE = re.compile(r"t=\s*([\d.]+)s\s+(\w[\w \-.]*?)\s*(?:\(elixir [\d.]+, their units (\d+)\))?\s*->\s+(\S+) \((\d+)\)")
PAT_MATCH = re.compile(r"=== match (\d+)")

ROWS = [
    # tag, log, match#, result, crowns ours, crowns theirs
    ("080015", "runs/ladder5-0759.log", 1, "win", 3, 1),
    ("080406", "runs/ladder5-0759.log", 2, "loss", 0, 1),
    ("080728", "runs/ladder5-0759.log", 3, "loss", 1, 3),
    ("081235", "runs/ladder5-0759.log", 4, "loss", 0, 1),
    ("081558", "runs/ladder5-0759.log", 5, "loss", 1, 2),
    ("233834", "runs/v76-2338.log", 1, "win", 3, 0),
    ("234244", "runs/v76b-2342.log", 1, "win", 1, 0),
    ("234625", "runs/v76c-2345.log", 1, "win", 3, 2),
]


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
            cur.append({"t": float(d.group(1)), "card": d.group(4), "cost": int(d.group(5))})
    return out


def main():
    print(f"{'match':<8} {'res':<5} {'cr':<4} {'dur':>4} {'dep':>3} {'elx':>4} {'e/cr':>5} "
          f"{'sil%':>5} {'silN':>4} {'giantN':>6} {'1stour_td':>9} {'1sttheir_td':>11}")
    tot = dict(w_spend=0, w_cr=0, l_spend=0, l_cr=0)
    for tag, log, n, res, co, ct in ROWS:
        rows = list(csv.DictReader(open(os.path.join(OUT, f"tower-ts-{tag}.csv"),
                                       encoding="utf-8-sig")))
        dep = deploys(log, n)
        N = len(rows)
        dur = dep[-1]["t"]
        step = dur / max(1, N - 1)
        spend = sum(d["cost"] for d in dep)
        gaps = [(a["t"], b["t"], b["card"]) for a, b in zip(dep, dep[1:])]
        long = [g for g in gaps if g[1] - g[0] >= 12]
        sil = sum(g[1] - g[0] for g in long)
        giant = sum(1 for g in long if g[2] == "Giant")

        def first_dead(key):
            s = [float(r[key]) for r in rows]
            for i in range(len(s) - 4):
                if s[i] == 0 and all(v == 0 for v in s[i:i + 5]):
                    return i * step
            return None

        def first_damage(key):
            s = [float(r[key]) for r in rows]
            base = s[0]
            for i, v in enumerate(s):
                if v < base * 0.92 and v > 0:
                    return i * step
            return None

        ot = min([x for x in (first_damage("ourL"), first_damage("ourR")) if x], default=None)
        tt = min([x for x in (first_dead("theirL"), first_dead("theirR")) if x], default=None)
        print(f"{tag:<8} {res:<5} {co}-{ct:<2} {dur:>4.0f} {len(dep):>3} {spend:>4} "
              f"{spend/co if co else float('inf'):>5.0f} {100*sil/dur:>4.0f}% {len(long):>4} {giant:>6} "
              f"{ot if ot else -1:>9.0f} {tt if tt else -1:>11.0f}")
        if res == "win":
            tot["w_spend"] += spend
            tot["w_cr"] += co
        else:
            tot["l_spend"] += spend
            tot["l_cr"] += co
    print(f"\nwins : {tot['w_cr']} crowns on {tot['w_spend']} elixir  -> {tot['w_spend']/tot['w_cr']:.0f} elixir/crown")
    print(f"losses: {tot['l_cr']} crowns on {tot['l_spend']} elixir -> "
          f"{tot['l_spend']/max(1,tot['l_cr']):.0f} elixir/crown")


if __name__ == "__main__":
    main()
