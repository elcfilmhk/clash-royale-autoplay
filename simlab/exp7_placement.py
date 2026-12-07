"""Experiment 7: where should a CYCLE card be placed? The measured question from the ladder.

Live evidence that motivated this: v7.3 put our units on the enemy half in 1 of 102 and 2 of 117 frames and dealt
0 tower damage, while v6.3 (which cycles to the bridge) dealt 4,616 and won. Moving the ranged cards forward in
v7.5 then lost a match with 0 crossing frames. The two live data points disagree, which is exactly when to stop
spending ladder matches and measure it in the simulator.

Setup: the cycle-only policy (cheapest affordable troop, no defence, no spells, no push - the v6.3 shape) against
the fixed reference opponent, sides swapped every other match. The only variable is the y the cycle card is sent
to, in own-half tiles (4.2 = our back wall, 16 = the river).

    N_MATCHES=200 python simlab/exp7_placement.py

Discipline: a candidate only counts if its 95% interval sits entirely above the incumbent's point estimate.
"""
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import runner as R          # noqa: E402
import strategies as ST     # noqa: E402

N = int(os.environ.get("N_MATCHES", "200"))
SEED0 = 1000
REFERENCE = ST.reference()

# The whole deck cycles; only the depth changes. 7.0 is what the corpus fitted for ranged cards, 13.0 the
# bridge, 11.0 the mid-point the live bot used as cycle_y.
CONFIGS = {
    "back 7.0 (corpus)": {"Archers": 7.0, "Musketeer": 7.0, "Minions": 7.0, "Knight": 7.0, "MiniPekka": 7.0},
    "mid 11.0": {"Archers": 11.0, "Musketeer": 11.0, "Minions": 11.0, "Knight": 11.0, "MiniPekka": 11.0},
    "bridge 13.0": {"Archers": 13.0, "Musketeer": 13.0, "Minions": 13.0, "Knight": 13.0, "MiniPekka": 13.0},
    "ranged fwd 13 / melee back 7": {"Archers": 13.0, "Musketeer": 13.0, "Minions": 13.0,
                                     "Knight": 7.0, "MiniPekka": 7.0},
    "ranged back 7 / melee fwd 13": {"Archers": 7.0, "Musketeer": 7.0, "Minions": 7.0,
                                     "Knight": 13.0, "MiniPekka": 13.0},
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
    print(f"cycle-only policy, {N} matches per config, fixed reference opponent, sides swapped\n")
    rows = []
    for name, placement in CONFIGS.items():
        pol = ST.make_policy(allowed=ST.ALL, use_push=False, placement=placement, name=name)
        t0 = time.time()
        wr, dealt, lost = evaluate(pol)
        lo, hi = ci(wr, N)
        rows.append((name, wr, lo, hi, dealt, lost))
        print(f"  {name:<30} win {wr*100:5.1f}%  CI [{lo*100:4.1f}, {hi*100:4.1f}]  "
              f"dealt {dealt:7.0f}  conceded {lost:7.0f}  ({time.time()-t0:.0f}s)")

    best = max(rows, key=lambda r: r[1])
    inc = next(r for r in rows if r[0].startswith("back"))
    print(f"\n  incumbent (back 7.0): {inc[1]*100:.1f}%   best: {best[0]} {best[1]*100:.1f}%")
    if best[0] != inc[0] and best[2] > inc[1]:
        print("  -> candidate's 95% interval sits entirely above the incumbent's point estimate: it counts.")
    else:
        print("  -> no candidate clears the incumbent by that rule; keep the incumbent.")
    out = os.path.join(os.path.dirname(__file__), "exp7_placement.json")
    json.dump([{"config": r[0], "win_rate": r[1], "ci": [r[2], r[3]], "dealt": r[4], "conceded": r[5]}
               for r in rows], open(out, "w"), indent=1)
    print(f"  wrote {out}")


if __name__ == "__main__":
    main()
