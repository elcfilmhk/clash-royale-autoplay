import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location("dx", os.path.join(os.path.dirname(os.path.abspath(__file__)), "day_extras_1226.py"))
# avoid running the module's top-level print blocks: copy fisher here instead
from math import comb


def fisher(a, b, c, d):
    n = a + b + c + d
    p = lambda a_, b_, c_, d_: comb(a_ + b_, a_) * comb(c_ + d_, c_) / comb(n, a_ + c_)
    r1 = a + b; c1 = a + c
    p0 = p(a, b, c, d)
    tot = 0.0
    for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1):
        y = r1 - x; z = c1 - x; w = n - r1 - z
        pp = p(x, y, z, w)
        if pp <= p0 + 1e-12:
            tot += pp
    return tot


print("run6 vs run5", round(fisher(14, 16, 9, 20), 3))
print("v28 today vs v28 yest", round(fisher(72, 163 - 72, 93, 207 - 93), 3))
print("v28 vs v29 pooled", round(fisher(165, 370 - 165, 85, 210 - 85), 3))
print("v29 today vs yest", round(fisher(13, 17, 72, 108), 3))
print("day vs yest", round(fisher(85, 108, 177, 239), 3))
