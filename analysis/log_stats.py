"""Per-match metrics straight out of the ladder/v76 logs (no game, no device)."""
import glob
import os
import re
import statistics
import sys
from datetime import datetime, timedelta

PAT_TS = re.compile(r"^(\d{10}\.\d{3})\s+(.*)$")
PAT_DECIDE = re.compile(r"t=\s*([\d.]+)s\s+(\w[\w \-.]*?)\s*(?:\(elixir [\d.]+, their units (\d+)\))?\s*->\s*(\S+) \((\d+)\) @\((\d+), (\d+)\) elixir_before=([\d.]+)")
PAT_MATCH = re.compile(r"=== match (\d+) \(strategy v([\d.]+)\)")
PAT_RESULT = re.compile(r"RESULT: (\w+).*?deploys=(\d+) defends=(\d+)")
PAT_ELIX = re.compile(r"elixir: generated (\d+), spent (\d+)")
PAT_CLOCK = re.compile(r"\[clock\] t=(\d+)s elixir_rate=(\d+)x elixir=(\S+) conf=([\d.]+)")
PAT_PLACE = re.compile(r"\[place\] (.+?)\s+(OPENING|PUSH|CYCLE|DEFEND|PRESSURE|SPELL)\s+aim=\((\d+),\s*(\d+)\)(.*?)(?:err=\s*([\d.]+)px)?\s*$")
PAT_PLAYED = re.compile(r"\[deploy\] .*?: played")


def parse(path):
    matches = []
    cur = None
    for raw in open(path, encoding="utf-8", errors="replace"):
        m = PAT_TS.match(raw.rstrip("\n"))
        if not m:
            continue
        ts, txt = float(m.group(1)), m.group(2)
        mm = PAT_MATCH.search(txt)
        if mm:
            cur = {"strategy": mm.group(2), "epoch": ts, "n": int(mm.group(1)),
                   "deploys": [], "clocks": [], "result": None, "t_end": 0.0,
                   "cast": 0, "their_units": [], "summary_elix": None}
            matches.append(cur)
            continue
        if cur is None:
            continue
        d = PAT_DECIDE.search(txt)
        if d:
            cur["deploys"].append({
                "t": float(d.group(1)), "reason": d.group(2).strip(), "their_units": d.group(3),
                "card": d.group(4), "cost": int(d.group(5)),
                "aim": (int(d.group(6)), int(d.group(7))), "elixir": float(d.group(8)),
                "epoch": ts})
            cur["t_end"] = max(cur["t_end"], float(d.group(1)))
            continue
        c = PAT_CLOCK.search(txt)
        if c:
            e = c.group(3)
            cur["clocks"].append({"t": int(c.group(1)), "mult": int(c.group(2)),
                                  "elixir": None if e == "None" else float(e)})
            cur["t_end"] = max(cur["t_end"], int(c.group(1)))
            continue
        r = PAT_RESULT.search(txt)
        if r:
            cur["result"] = r.group(1)
            cur["res_deploys"] = int(r.group(2))
            cur["defends"] = int(r.group(3))
            continue
        e = PAT_ELIX.search(txt)
        if e:
            cur["summary_elix"] = (int(e.group(1)), int(e.group(2)))
    return matches


def gen_elixir(dur, threshold2=120.0):
    """1 elixir / 2.8 s, 2x last minute, 3x overtime; the code uses 120 s for 2x."""
    t1 = min(dur, threshold2)
    t2 = min(max(0.0, dur - threshold2), 60.0)
    t3 = max(0.0, dur - threshold2 - 60.0)
    return t1 / 2.8 + t2 * 2 / 2.8 + t3 * 3 / 2.8


def main():
    files = sys.argv[1:] or ["runs/ladder5-0759.log", "runs/elix-0908.log",
                             "runs/elix2-0915.log", "runs/v76-2338.log",
                             "runs/v76b-2342.log", "runs/v76c-2345.log"]
    for path in files:
        ms = parse(path)
        if not ms:
            print(f"{path}: no matches")
            continue
        print(f"\n== {os.path.basename(path)}  ({len(ms)} matches)")
        print(f"{'#':>2} {'res':<4} {'dur':>4} {'dep':>3} {'dep/min':>6} {'spend':>5} {'gen':>5} "
              f"{'waste':>5} {'med gap':>7} {'max gap':>7} {'elix@dep':>8} {'>=9':>4} {'push':>4}")
        tot = {"W": 0, "L": 0}
        for i, m in enumerate(ms, 1):
            dep = m["deploys"]
            dur = m["t_end"] + 2
            spend = sum(d["cost"] for d in dep)
            gen = gen_elixir(dur)
            gaps = [b["t"] - a["t"] for a, b in zip(dep, dep[1:])]
            med_gap = statistics.median(gaps) if gaps else 0
            max_gap = max(gaps) if gaps else 0
            el = [d["elixir"] for d in dep]
            hi = sum(1 for e in el if e >= 8.5)
            pushes = sum(1 for d in dep if d["reason"].startswith("PUSH"))
            res = (m["result"] or "?")
            tot[res] = tot.get(res, 0) + 1
            print(f"{i:>2} {res:<4} {dur:>4.0f} {len(dep):>3} {len(dep)/(dur/60):>6.1f} {spend:>5} "
                  f"{gen:>5.0f} {100*(gen-spend)/gen:>4.0f}% {med_gap:>7.1f} {max_gap:>7.1f} "
                  f"{statistics.median(el) if el else 0:>8.2f} {hi:>4} {pushes:>4}")
        print(f"   record {'/'.join(f'{k}{v}' for k, v in tot.items() if k in 'WL')}")


if __name__ == "__main__":
    main()
