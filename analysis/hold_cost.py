"""How much elixir is thrown away while the bot holds for the Giant, and how often
a long silence ends in a Giant deploy."""
import csv
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.dirname(os.path.abspath(__file__))
PAT_TS = re.compile(r"^(\d{10}\.\d{3})\s+(.*)$")
PAT_DECIDE = re.compile(r"t=\s*([\d.]+)s\s+(\w[\w \-.]*?)\s*(?:\(elixir [\d.]+, their units (\d+)\))?\s*->\s*(\S+) \((\d+)\)")
PAT_MATCH = re.compile(r"=== match (\d+)")

MAP = {"080015": ("runs/ladder5-0759.log", 1, "win"), "080406": ("runs/ladder5-0759.log", 2, "loss"),
       "080728": ("runs/ladder5-0759.log", 3, "loss"), "081235": ("runs/ladder5-0759.log", 4, "loss"),
       "081558": ("runs/ladder5-0759.log", 5, "loss"), "233834": ("runs/v76-2338.log", 1, "win"),
       "234244": ("runs/v76b-2342.log", 1, "win"), "234625": ("runs/v76c-2345.log", 1, "win")}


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
            cur.append({"t": float(d.group(1)), "card": d.group(4),
                        "reason": d.group(2).strip()})
    return out


def main():
    agg = {"hold_s": 0.0, "gen": 0.0, "leak": 0.0, "gaps": 0, "gaps_giant": 0}
    for tag, (log, n, res) in MAP.items():
        rows = list(csv.DictReader(open(os.path.join(OUT, f"tower-ts-{tag}.csv"),
                                       encoding="utf-8-sig")))
        dep = deploys(log, n)
        N = len(rows)
        dur = dep[-1]["t"] if dep else N
        step = dur / max(1, N - 1)
        hold_s = gen = leak = 0.0
        for i, r in enumerate(rows):
            if not r["elixir"]:
                continue
            t = i * step
            mult = 1.0 if t < 120 else (2.0 if t < 180 else 3.0)
            e = float(r["elixir"])
            gen += step * mult / 2.8
            if e >= 9.0:
                hold_s += step
                leak += step * mult / 2.8 * min(1.0, (e - 8.9) / 1.1 if e < 10 else 1.0)
        gaps = [b["t"] - a["t"] for a, b in zip(dep, dep[1:])]
        long_gaps = [(a, b) for a, b in zip(dep, dep[1:]) if b["t"] - a["t"] >= 12]
        giant = sum(1 for a, b in long_gaps if b["card"] == "Giant")
        print(f"{tag} {res:<4}: hold>=9 {hold_s:5.1f}s ({100*hold_s/dur:4.0f}% of match)  "
              f"generated {gen:5.0f}  leaked-while-held {leak:5.0f} ({100*leak/max(gen,1e-9):3.0f}%)  "
              f"long gaps {len(long_gaps)}, ending in Giant {giant}")
        agg["hold_s"] += hold_s
        agg["gen"] += gen
        agg["leak"] += leak
        agg["gaps"] += len(long_gaps)
        agg["gaps_giant"] += giant
    print(f"\nTOTAL: hold {agg['hold_s']:.0f}s, generated {agg['gen']:.0f}, "
          f"held-while-capped {agg['leak']:.0f} ({100*agg['leak']/agg['gen']:.0f}%), "
          f"{agg['gaps_giant']}/{agg['gaps']} long gaps ended in a Giant")


if __name__ == "__main__":
    main()
