from math import comb

def fisher(a, b, c, d):
    # two-sided Fisher exact for [[a,b],[c,d]]
    n1 = a + b
    n2 = c + d
    k = a + c
    N = n1 + n2
    def p(x):
        return comb(n1, x) * comb(n2, k - x) / comb(N, k)
    obs = p(a)
    lo = max(0, k - n2)
    hi = min(k, n1)
    return sum(p(x) for x in range(lo, hi + 1) if p(x) <= obs * (1 + 1e-9))

pairs = [
    ("today all vs yday all", 26, 33, 27, 22),
    ("v13 vs v9.12 today", 12, 17, 14, 16),
    ("v13 vs yday v9.12", 12, 17, 27, 22),
    ("today v9.12 vs yday v9.12", 14, 16, 27, 22),
    ("last block run30 vs yday all", 2, 7, 27, 22),
]
for name, a, b, c, d in pairs:
    print(f"{name}: {a}/{a+b} vs {c}/{c+d}  fisher two-sided p={fisher(a,b,c,d):.4f}")
