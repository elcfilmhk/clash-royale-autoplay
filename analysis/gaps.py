"""Long silences: gaps between deploys > 12 s, what elixir did, and whether our towers bled."""
import csv
import os
import re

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
            cur.append({"t": float(d.group(1)), "card": d.group(4)})
    return out


def main():
    for tag, (log, n) in MAP.items():
        rows = list(csv.DictReader(open(os.path.join(OUT, f"tower-ts-{tag}.csv"),
                                       encoding="utf-8-sig")))
        dep = deploys(log, n)
        N = len(rows)
        dur = dep[-1]["t"] if dep else N
        step = dur / max(1, N - 1)
        el = [(float(r["elixir"]) if r["elixir"] else None) for r in rows]
        print(f"\n{tag}: {len(dep)} deploys over {dur:.0f}s")
        for a, b in zip(dep, dep[1:]):
            g = b["t"] - a["t"]
            if g < 12:
                continue
            i0, i1 = int(a["t"] / step), min(N - 1, int(b["t"] / step))
            seg = [e for e in el[i0:i1 + 1] if e is not None]
            our = min(float(rows[i]["ourL"]) + float(rows[i]["ourR"]) for i in range(i0, i1 + 1))
            dmg = (float(rows[i0]["ourL"]) + float(rows[i0]["ourR"])) - our
            print(f"   gap {g:4.1f}s  t={a['t']:5.1f}->{b['t']:5.1f}  elixir "
                  f"{min(seg) if seg else '?':>5}..{max(seg) if seg else '?':>5}  "
                  f"our tower HP lost {dmg:5.0f}px  "
                  f"({'capped' if seg and max(seg) >= 9.5 else 'under cap'})")


if __name__ == "__main__":
    main()
