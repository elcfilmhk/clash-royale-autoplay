"""Experiment 8: does ONE cheap defensive answer fix the 0-damage losses?

Live evidence: v6.3 (cycle-only, no defence) produced 4 consecutive wins, then 1W-5L. In every loss it dealt
exactly 0 tower damage and conceded about one tower (4,756-4,802 gold) - so the losses are close and are lost on
tower count, not on being overrun. v6.3 has defence disabled by design, so it cannot answer a push that reaches
our half.

Question: adding a single cheap defender only when a threat is already in our half - does that flip those losses,
or does it starve the cycle the way the earlier defence-heavy variants did?

    N_MATCHES=160 python simlab/exp8_defence.py

Discipline: a candidate counts only if its 95% interval sits entirely above the incumbent's point estimate.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import runner as R          # noqa: E402
import strategies as ST     # noqa: E402

N = int(os.environ.get("N_MATCHES", "160"))
SEED0 = 2100
REFERENCE = ST.reference()

CONFIGS = {
    "cycle only (v6.3)": dict(),
    "cycle + Knight defence": dict(defence=("Knight",)),
    "cycle + Knight/Valkyrie": dict(defence=("Knight", "Valkyrie")),
    "cycle + spells": dict(spells=("Fireball", "Arrows")),
    "cycle + Knight defence + spells": dict(defence=("Knight",), spells=("Fireball", "Arrows")),
}


def evaluate(policy, n=N):
    wins = 0
    dealt = lost = 0
    for i in range(n):
        swap = (i % 2 == 1)
        a, b = (REFERENCE, policy) if swap else (policy, REFERENCE)
        m = R.play_match(a, b, seed=SEED0 + i // 2, rng_seed=SEED0 + i)
        mine = 1 if swap else 0
        if m["winner"] == mine:
            wins += 1
        dealt += sum(m["tower_dealt"]) if mine == 0 else sum(m["tower_lost"])
        lost += sum(m["tower_lost"]) if mine == 0 else sum(m["tower_dealt"])
    return wins / n, dealt / n, lost / n


def ci(p, n):
    se = math.sqrt(max(p * (1 - p), 1e-9) / n)
    return p - 1.96 * se, p + 1.96 * se


def main():
    print(f"cycle policy variants, {N} matches each, fixed reference opponent, sides swapped\n")
    rows = []
    for name, kw in CONFIGS.items():
        pol = ST.make_policy(allowed=ST.ALL, use_push=False, name=name, **kw)
        wr, dealt, lost = evaluate(pol)
        lo, hi = ci(wr, N)
        rows.append((name, wr, lo, hi, dealt, lost))
        print(f"  {name:<32} win {wr*100:5.1f}%  CI [{lo*100:4.1f}, {hi*100:4.1f}]  "
              f"dealt {dealt:7.0f}  conceded {lost:7.0f}")
    inc = rows[0]
    best = max(rows[1:], key=lambda r: r[1]) if len(rows) > 1 else inc
    print(f"\n  incumbent: {inc[1]*100:.1f}%   best candidate: {best[0]} {best[1]*100:.1f}%")
    print("  -> candidate counts" if best[2] > inc[1] else
          "  -> no candidate clears the incumbent's point estimate; keep cycle-only")
    out = os.path.join(os.path.dirname(__file__), "exp8_defence.json")
    json.dump([{"config": r[0], "win_rate": r[1], "ci": [r[2], r[3]], "dealt": r[4], "conceded": r[5]}
               for r in rows], open(out, "w"), indent=1)
    print(f"  wrote {out}")


if __name__ == "__main__":
    main()
