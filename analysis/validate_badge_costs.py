"""Final badge-cost validation numbers (offset-agnostic windows).

Writes /tmp/cra-daily/badge_final.json and prints the tables used in docs/BADGE-VALIDATION.md.
"""
import glob
import json
import os
import re
from collections import Counter

import numpy as np
from PIL import Image

from autoplay.senses import SLOTS, Senses

ROOT = "/tmp/cra-daily/runs/frames"
LOG = os.path.expanduser("~/.hermes/cra/daily/2026-12-13.out")
BADGE = (-20, 46, 20, 78)
DEC = re.compile(r"t=\s*([0-9.]+)s .*?-> ([A-Za-z .]+?) \((\d+)\) @.*?elixir_before=([0-9.]+)")

z = np.load("/Users/jerryho/.hermes/cache/scratch/cra/data/badge_costs.npz")
C, CO = z["centers"], z["cost_by_cluster"]


def feat(img):
    a = np.asarray(img.convert("RGB")).astype(np.int16)
    lum = a.max(axis=2)
    thr = max(90, 0.72 * float(np.percentile(lum, 97)))
    w = lum > thr
    if w.sum() < 6:
        return None
    ys, xs = np.where(w)
    cr = Image.fromarray((w[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype(np.uint8))
    return (np.asarray(cr.resize((20, 20), Image.LANCZOS), dtype=np.float32) / 255).ravel()


def badge(img):
    out, ds = [], []
    for cx, cy in SLOTS:
        v = feat(Image.fromarray(img[cy + BADGE[1]:cy + BADGE[3], cx + BADGE[0]:cx + BADGE[2]]))
        if v is None:
            return None, None
        d2 = ((C - v) ** 2).sum(1)
        k = int(np.argmin(d2))
        out.append(int(CO[k])); ds.append(float(d2[k] ** 0.5))
    return out, ds


matches, cur = [], None
for ln in open(LOG, errors="replace"):
    if ln.startswith("=== match"):
        cur = []
        matches.append(cur)
        continue
    if cur is not None:
        m = DEC.search(ln)
        if m:
            cur.append((float(m.group(1)), m.group(2).strip(), int(m.group(3)), float(m.group(4))))

dirs = sorted(glob.glob(f"{ROOT}/*/"))
senses = Senses()
F = {}
for mi, d in enumerate(dirs):
    fr = []
    for l in open(d + "manifest.jsonl"):
        r = json.loads(l)
        im = np.asarray(Image.open(d + r["f"]).convert("RGB"))
        if im.shape[:2] != (1340, 800):
            continue
        try:
            rd = senses.read(im)
        except Exception:
            continue
        if rd.get("elixir") is None:
            continue
        cs, ds = badge(im)
        if cs is None:
            continue
        fr.append((float(r["t"]), rd["elixir"], cs, ds, rd))
    fr.sort()
    F[mi] = fr

R = {}
allrows = [r for v in F.values() for r in v]
R["matches"] = len(dirs)
R["decisions"] = sum(len(m) for m in matches)
plays = [(mi, T, card, cost) for mi, ev in enumerate(matches) for (T, card, cost, e), nxt in
         zip(ev, ev[1:]) if e - nxt[3] > 0.5]
R["confirmed_plays"] = len(plays)
R["frames"] = len(allrows)
R["slot_reads"] = 4 * len(allrows)

# 1. distribution
c = Counter(x for r in allrows for x in r[2])
R["dist"] = {k: [c[k], round(c[k] / (4 * len(allrows)), 4)] for k in sorted(c)}
R["dist_by_slot"] = {}
for i in range(4):
    cc = Counter(r[2][i] for r in allrows)
    R["dist_by_slot"][i] = {k: round(cc[k] / len(allrows), 4) for k in sorted(cc)}
obs = np.array([[sum(1 for r in allrows if r[2][i] == x) for x in (2, 3, 4, 5)] for i in range(4)], float)
p = np.array([0.25, 0.25, 0.375, 0.125])
R["chi2_slot_vs_marginal"] = round(float(((obs - obs.sum(1, keepdims=True) * p) ** 2 /
                                          (obs.sum(1, keepdims=True) * p)).sum()), 1)

# 2. stability on elixir-flat pairs away from decisions
chg_flat = same_flat = chg_drop = same_drop = 0
per_slot_same = per_slot_tot = 0
for mi, fr in F.items():
    for (t0, e0, c0, d0, _), (t1, e1, c1, d1, _) in zip(fr, fr[1:]):
        if t1 - t0 > 2.0:
            continue
        if any(abs(t0 - T) < 2.0 for T, _, _ in [(x[0], 0, 0) for x in matches[mi]]):
            continue
        drop = (e1 - e0) < -0.6
        changed = sorted(c0) != sorted(c1)
        if drop:
            chg_drop += changed; same_drop += (not changed)
        else:
            chg_flat += changed; same_flat += (not changed)
            per_slot_tot += 4
            per_slot_same += sum(c0[i] == c1[i] for i in range(4))
R["stability"] = {"elixir_flat_pairs": chg_flat + same_flat,
                  "multiset_changed": chg_flat, "multiset_same": same_flat,
                  "change_rate": round(chg_flat / max(chg_flat + same_flat, 1), 3),
                  "slot_same_rate": round(per_slot_same / max(per_slot_tot, 1), 3),
                  "pairs_with_elixir_drop": chg_drop + same_drop,
                  "pairs_with_drop_and_change": chg_drop}

# 3. same card (art matcher) same slot across frames: agreement, split by ready flip
a1 = d1_ = 0
fa = fd = 0
for mi, fr in F.items():
    for (t0, e0, c0, d0, r0), (t1, e1, c1, d1, r1) in zip(fr, fr[1:]):
        if t1 - t0 > 2.0:
            continue
        for i in range(4):
            if r0["hand"][i]["name"] != r1["hand"][i]["name"]:
                continue
            flip = r0["hand"][i]["ready"] != r1["hand"][i]["ready"]
            same = c0[i] == c1[i]
            if flip:
                fa += same; fd += (not same)
            else:
                a1 += same; d1_ += (not same)
R["same_card"] = {"stable_appearance": [a1 + d1_, a1, round(a1 / max(a1 + d1_, 1), 3)],
                  "affordability_flip": [fa + fd, fa, round(fa / max(fa + fd, 1), 3)]}

# 4. necessary condition (pre window is entirely before the play under any plausible offset)
rows = []
for mi, T, card, cost in plays:
    pre = [r for r in F[mi] if T - 5.0 <= r[0] <= T - 1.5]
    post = [r for r in F[mi] if T + 2.0 <= r[0] <= T + 5.0]
    if not pre:
        continue
    hits = [cost in r[2] for r in pre]
    mb = Counter(pre[len(pre) // 2][2])
    row = {"mi": mi, "T": T, "card": card, "cost": cost, "n": len(pre),
           "hit_rate": sum(hits) / len(hits), "any": any(hits), "all": all(hits),
           "sample": pre[-1][2]}
    if post:
        ma = Counter(post[0][2])
        row["overlap"] = sum(min(mb[v], ma[v]) for v in set(mb) | set(ma))
    rows.append(row)
h = sum(r["hit_rate"] * r["n"] for r in rows); n = sum(r["n"] for r in rows)
R["necessary"] = {"plays": len(rows), "frame_reads": n, "frame_hit_rate": round(h / n, 3),
                  "play_any": sum(r["any"] for r in rows), "play_all": sum(r["all"] for r in rows),
                  "by_cost": {x: [sum(1 for r in rows if r["cost"] == x),
                                  sum(1 for r in rows if r["cost"] == x and r["any"])] for x in (2, 3, 4, 5)},
                  "overlap_hist": dict(sorted(Counter(r["overlap"] for r in rows if "overlap" in r).items()))}
# null: the played cost present in four costs drawn from the model's own marginal
# (shuffling inside a frame is a no-op - the multiset is invariant - so draw from the pooled bag)
rng = np.random.default_rng(1)
bag = np.array([2, 3, 4, 5]); pv = np.array([R["dist"][k][1] for k in (2, 3, 4, 5)]); pv = pv / pv.sum()
null = []
for _ in range(2000):
    hh = tt = 0
    for r in rows:
        for _ in range(r["n"]):
            tt += 1; hh += int(r["cost"] in rng.choice(bag, 4, p=pv))
    null.append(hh / max(tt, 1))
R["necessary"]["bag_null"] = round(float(np.mean(null)), 3)
R["necessary"]["p_value"] = round(float(np.mean(np.array(null) <= h / n)), 4)
# deck null: uniform hand of four distinct cards from the 8-card deck
from math import comb
R["necessary"]["deck_null"] = {k: round(1 - comb(8 - n, 4) / comb(8, 4), 3) for k, n in ((2, 2), (3, 2), (4, 3), (5, 1))}

# 5. cost-5 specificity
R["cost5"] = {"by_slot": [sum(1 for r in allrows if r[2][i] == 5) for i in range(4)],
              "per_frame": round(sum(r[2].count(5) for r in allrows) / len(allrows), 3),
              "frames_with_2": sum(1 for r in allrows if r[2].count(5) >= 2)}

# 6. read distance
all_d = [x for r in allrows for x in r[3]]
R["dist_quantiles"] = {q: round(float(np.quantile(all_d, q)), 2) for q in (0.1, 0.5, 0.9)}
R["dist_gt8"] = round(float(np.mean(np.array(all_d) > 8)), 3)

print(json.dumps(R, indent=1))
json.dump(R, open("/tmp/cra-daily/badge_final.json", "w"), indent=1)
json.dump(rows, open("/tmp/cra-daily/badge_final_plays.json", "w"), indent=1)
