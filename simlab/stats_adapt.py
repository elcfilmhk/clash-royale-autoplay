import json
import math

d = json.load(open("/Users/jerryho/.hermes/cache/scratch/cra/simlab/adapt_results.json"))
res = d["results"]


def z2(w1, n1, w2, n2):
    p1, p2 = w1 / n1, w2 / n2
    p = (w1 + w2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se if se else 0.0
    # two-sided normal p
    pv = math.erfc(abs(z) / math.sqrt(2))
    return z, pv


print(f"{'archetype':10} {'cycle':>6} {'adapt':>6} {'diff':>6} {'z':>5} {'p':>7}   {'dmg+/- cycle':>18} {'dmg+/- adapt':>18}  {'read acc':>8}")
for arch, rows in res.items():
    c, a = rows["cycle-only"], rows["adaptive"]
    z, pv = z2(a["wins"], a["n"], c["wins"], c["n"])
    acc = a["tag_acc"]
    print(f"{arch:10} {100*c['win']:6.1f} {100*a['win']:6.1f} {100*(a['win']-c['win']):+6.1f} {z:5.2f} {pv:7.4f}   "
          f"{c['dealt']:7.0f}/{c['lost']:<7.0f} {a['dealt']:7.0f}/{a['lost']:<7.0f}  "
          f"{'-' if acc is None else f'{100*acc:.0f}%':>8}")
    o = rows["oracle"]
    zo, po = z2(o["wins"], o["n"], a["wins"], a["n"])
    print(f"{'':10} oracle {100*o['win']:6.1f} (vs adaptive z={zo:5.2f} p={po:.3f})  v7.3 {100*rows['v7.3']['win']:5.1f}")
