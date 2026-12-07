"""Diagnostic: does the switch change the DEPLOY RATE? (the currency that decides these matches)

Runs the same paired cells as exp6 and counts accepted deploys per match for the candidate, plus how
often the win-condition card is played.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import adaptive as AD
import evalutil as EU
import live_policies as LP
import opponents as OPP
import runner as R

ARCH = os.environ.get("ARCH", "beatdown")
N = int(os.environ.get("N_MATCHES", "40"))


def deploys(pol, arch, n=N, seed0=71000):
    deck = OPP.ARCHETYPES[arch]["deck"]
    total = []
    for i in range(n):
        swap = i % 2 == 1
        opp = OPP.make_archetype(arch)
        if swap:
            a, b, da, db, mine = opp, pol, deck, EU.OURS, 1
        else:
            a, b, da, db, mine = pol, opp, EU.OURS, deck, 0
        m = R.play_match(a, b, seed=seed0 + i // 2, deck_a=da, deck_b=db, command_delay_ticks=EU.DELAY)
        ev = [e for e in m["events"] if e["team"] == mine]
        total.append(len(ev))
    return sum(total) / n, min(total), max(total)


if __name__ == "__main__":
    arms = [("cycle-only", LP.cycle_only()), ("adaptive", AD.make_adaptive(name="adaptive")),
            ("oracle", AD.make_adaptive(oracle_tag=ARCH, name=f"oracle:{ARCH}")),
            ("v7.3", LP.v73_giant_first())]
    print(f"{ARCH}: deploys per match (mean/min/max) over {N} paired matches")
    for label, pol in arms:
        mean, lo, hi = deploys(pol, ARCH)
        print(f"  {label:10} {mean:5.1f}  ({lo}-{hi})")
