#!/usr/bin/env python3
import glob, os, re, statistics
D = os.path.expanduser("~/.hermes/cra/daily")
for day in ("2026-12-20", "2026-12-21"):
    files = sorted(glob.glob(f"{D}/{day}-ladder-run*.out"), key=lambda p: int(re.search(r"run(\d+)", p).group(1)))
    leak = []; unsp = []; spent = []; gen = []; ft = []; gaveup = 0; unaff = 0; retried = 0
    n = 0
    for f in files:
        for line in open(f, errors="replace"):
            m = re.search(r"elixir: generated (\d+), spent (\d+) \((\d+)%\), leaked at cap (\d+) \((\d+)%\), unspent (-?\d+)%", line)
            if m:
                n += 1; gen.append(int(m.group(1))); spent.append(int(m.group(3))); leak.append(int(m.group(5))); unsp.append(int(m.group(6)))
            m = re.search(r"frame time: mean (\d+) ms", line)
            if m: ft.append(int(m.group(1)))
            m = re.search(r"deploys: confirmed hand=(\d+).*retried=(\d+) gaveup=(\d+) unknown=(\d+) unaffordable=(\d+)", line)
            if m:
                retried += int(m.group(2)); gaveup += int(m.group(3)); unaff += int(m.group(5))
    print(day, "n", n, "spent% mean", round(statistics.mean(spent),1), "leak% mean", round(statistics.mean(leak),1),
          "unspent% mean", round(statistics.mean(unsp),1), "frame_ms median", statistics.median(ft) if ft else None,
          "gaveup", gaveup, "unaffordable", unaff, "retried", retried)
