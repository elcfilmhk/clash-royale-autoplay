#!/usr/bin/env python3
import math
def fisher(a, b, c, d):
    n1 = a+b; n2 = c+d; k = a+c; N = n1+n2
    def p(x): return math.comb(n1, x)*math.comb(n2, k-x)/math.comb(N, k)
    obs = p(a); lo = max(0, k-n2); hi = min(k, n1)
    return sum(p(x) for x in range(lo, hi+1) if p(x) <= obs*(1+1e-9))
cases = {
 "yday v9.12 98/225 vs today v9.12 34/117": (98,225-98,34,117-34),
 "today v9.12 34/117 vs v9.13 21/70": (34,117-34,21,70-21),
 "yday all 102/244 vs today all 58/195": (102,244-102,58,195-58),
 "yday v9.12 98/225 vs today v9.13 21/70": (98,225-98,21,70-21),
}
for k,(a,b,c,d) in cases.items(): print(f"{k}: p={fisher(a,b,c,d):.4f}")
