#!/usr/bin/env python3
"""Per-match tower timing + deploy rate for one ladder log (sanity check)."""
import re
import statistics
import sys

MATCH = re.compile(r"^=== match (\d+)")
LOST = re.compile(r"\[towers\]\s+LOST a tower at t=([\d.]+)s \(ours (\d+)->(\d+)\)")
DPM = re.compile(r"deploys/min:\s*([\d.]+)")
RES = re.compile(r"^\s*RESULT:\s*(\w+)")

path = sys.argv[1]
first, dpm, per = [], [], []
cur = None
for line in open(path, errors="replace"):
    if MATCH.match(line):
        if cur:
            per.append(cur)
        cur = {"n": int(MATCH.match(line).group(1)), "first": None, "dpm": None,
               "subs": [], "res": None}
        continue
    if cur is None:
        continue
    m = RES.match(line)
    if m:
        cur["res"] = m.group(1)
        continue
    m = LOST.search(line)
    if m and cur["first"] is None:
        cur["first"] = float(m.group(1))
        cur["subs"].append((m.group(2), m.group(3)))
    m = DPM.search(line)
    if m:
        cur["dpm"] = float(m.group(1))
if cur:
    per.append(cur)

for p in per:
    if p["first"] is not None:
        first.append(p["first"])
    if p["dpm"] is not None:
        dpm.append(p["dpm"])
    if p["subs"]:
        for a, b in p["subs"]:
            per_second = (a, b)

# debounce check: consecutive identical (a,b) transitions inside a match are duplicates
dups = 0
for p in per:
    seen = set()
    for s in p["subs"]:
        if s in seen:
            dups += 1
        seen.add(s)

nolost = [p["n"] for p in per if p["first"] is None and p["res"] is not None]
print("matches:", len(per))
print("first-tower-lost: n=%d median=%.1fs min=%.1fs max=%.1fs" %
      (len(first), statistics.median(first), min(first), max(first)))
print("duplicate transitions (debounce):", dups)
print("dpm: median=%.1f mean=%.1f min=%.1f lt5=%d lt8=%d" %
      (statistics.median(dpm), statistics.mean(dpm), min(dpm),
       sum(1 for d in dpm if d < 5), sum(1 for d in dpm if d < 8)))
print("matches with no tower lost:", len(nolost), nolost)
print("first-lost under 40s:", sum(1 for x in first if x < 40))
print("matches:", [p["n"] for p in per], "results:", [p["res"] for p in per])
