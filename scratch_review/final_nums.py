import json, math

t = json.load(open('/Users/jerryho/.hermes/cache/scratch/cra/scratch_review/today.json'))
seq = t['seq']
print('last10', seq[-10:], 'wins', seq.count('W'), 'n', len(seq))


def wilson(w, n, z=1.96):
    p = w / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(100 * x, 1) for x in ((c - m) / d, (c + m) / d)]


print('v7.23 53/135 CI', wilson(53, 135))
print('v9.14 6/20 CI', wilson(6, 20))
print('today', wilson(68, 195))
print('yest', wilson(122, 417))
