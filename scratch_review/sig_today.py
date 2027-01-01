import json, math

base = '/Users/jerryho/.hermes/cache/scratch/cra/scratch_review/'
t = json.load(open(base + 'today.json'))
y = json.load(open(base + 'yesterday.json'))


def lchoose(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def logpmf(k, a, b, n):
    return lchoose(a, k) + lchoose(b, n - k) - lchoose(a + b, n)


def fisher(a, b, c, d):
    n = a + b + c + d
    r1 = a + b
    obs = logpmf(a, a + c, b + d, r1)
    lo = max(0, r1 - (b + d))
    hi = min(a + c, r1)
    tot = 0.0
    for k in range(lo, hi + 1):
        lp = logpmf(k, a + c, b + d, r1)
        if lp <= obs + 1e-9:
            tot += math.exp(lp)
    return min(1.0, tot)


print('today 68/195 vs yest 122/417: p =', round(fisher(68, 127, 122, 295), 4))
print('v7.23 today 53/135 vs yest ALL 122/417: p =', round(fisher(53, 82, 122, 295), 4))
print('v7.23 53/135 vs v9.12 yest 53/128: p =', round(fisher(53, 82, 53, 128), 4))
print('v7.23 53/135 vs 0.45: z =', round((53 / 135 - 0.45) / math.sqrt(0.45 * 0.55 / 135), 2))
