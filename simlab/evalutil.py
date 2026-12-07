"""One paired-evaluation implementation, so calibration and the experiment cannot disagree.

Every previous script here wrote its own swap/accounting block and two of them counted the wrong
team's win (the calibration table labelled the baseline's win rate as the archetype's; a sanity check
that "always put the opponent on team 0" silently ran every seed twice in the same configuration).
This module is the single source of truth:

    result = paired_eval(candidate, archetype="air", n=120, seed0=71000)

`candidate` plays team 0 on even i and team 1 on odd i, the archetype takes the other side, and the
same seed is used for both halves of a pair. `win` is always the candidate's win rate.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import opponents as OPP
import runner as R

OURS = ["Knight", "Archer", "Minions", "Arrows", "Fireball", "Giant", "MiniPekka", "Musketeer"]
DELAY = int(os.environ.get("DELAY", "30"))


def paired_eval(candidate, archetype, n=120, seed0=71000, delay=DELAY, deck=None):
    deck = deck or OPP.ARCHETYPES[archetype]["deck"]
    W = D = L = dealt = lost = 0
    side = {0: [0, 0], 1: [0, 0]}          # team -> [wins, games] for the candidate
    for i in range(n):
        swap = i % 2 == 1
        opp = OPP.make_archetype(archetype)
        if swap:
            a, b, deck_a, deck_b, mine = opp, candidate, deck, OURS, 1
        else:
            a, b, deck_a, deck_b, mine = candidate, opp, OURS, deck, 0
        m = R.play_match(a, b, seed=seed0 + i // 2, deck_a=deck_a, deck_b=deck_b,
                         command_delay_ticks=delay)
        w = m["winner"]
        won = (w == mine)
        if won:
            W += 1
        elif w in (-1, None):
            D += 1
        else:
            L += 1
        side[mine][1] += 1
        side[mine][0] += 1 if won else 0
        dealt += sum(m["tower_dealt"]) if mine == 0 else sum(m["tower_lost"])
        lost += sum(m["tower_lost"]) if mine == 0 else sum(m["tower_dealt"])
    return dict(n=n, wins=W, draws=D, losses=L, win=W / n,
                dealt=dealt / n, lost=lost / n,
                win_as_0=side[0][0] / max(side[0][1], 1),
                win_as_1=side[1][0] / max(side[1][1], 1))
