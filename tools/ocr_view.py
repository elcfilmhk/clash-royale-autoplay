#!/usr/bin/env python3
"""Print OCR lines with centres: y0 x0 x1 text -> sorted reading order."""
import sys, json

d = json.load(open(sys.argv[1]))
lines = d.get("lines", d if isinstance(d, list) else [])
minconf = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
for l in sorted(lines, key=lambda v: (round(v.get("y0", 0) / 20), v.get("x0", 0))):
    if l.get("conf", 1) < minconf:
        continue
    y = (l.get("y0", 0) + l.get("y1", 0)) / 2
    x = (l.get("x0", 0) + l.get("x1", 0)) / 2
    print(f"{int(y):5d} {int(x):5d}  {l.get('text')}")
