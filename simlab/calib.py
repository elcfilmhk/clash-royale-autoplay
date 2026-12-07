"""Calibration with the shared, correct evaluator: how does each fixed arm do vs each archetype?

Also measures the SIDE BIAS of the engine (identical policy on both sides), because a one-sided engine
would make every unpaired number meaningless.

    python calib.py            # N=60 per cell
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
import evalutil as EU
import live_policies as LP
import opponents as OPP
import runner as R

if __name__ == "__main__":
    n = int(os.environ.get("N_MATCHES", "60"))
    t0 = time.time()

    # side bias: the same policy on both sides, 40 matches
    same = LP.cycle_only()
    r = EU.paired_eval(same, "beatdown", n=2, seed0=1)  # warm-up only; real check below
    w0 = w1 = g0 = g1 = 0
    for i in range(40):
        m = R.play_match(LP.cycle_only(), LP.cycle_only(), seed=900 + i,
                         deck_a=EU.OURS, deck_b=EU.OURS, command_delay_ticks=EU.DELAY)
        if m["winner"] == 0:
            w0 += 1
        elif m["winner"] == 1:
            w1 += 1
        g0 += 1
    print(f"side bias (same policy both sides): team0 {w0}/40 wins, team1 {w1}/40\n")

    arms = [("cycle-only", LP.cycle_only), ("v7.3", LP.v73_giant_first)]
    print(f"{'archetype':10} {'arm':10} {'win%':>6} {'W/D/L':>10} {'dmg+':>6} {'dmg-':>6} "
          f"{'as0':>5} {'as1':>5}")
    print("-" * 62)
    for arch in OPP.ARCHETYPES:
        for label, factory in arms:
            r = EU.paired_eval(factory(), arch, n=n)
            print(f"{arch:10} {label:10} {100*r['win']:6.1f} {r['wins']:3}/{r['draws']:2}/{r['losses']:3} "
                  f"{r['dealt']:6.0f} {r['lost']:6.0f} {100*r['win_as_0']:5.0f} {100*r['win_as_1']:5.0f}")
    print(f"\n{time.time()-t0:.0f}s")
