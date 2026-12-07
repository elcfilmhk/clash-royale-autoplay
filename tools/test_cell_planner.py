"""Regression checks for the device cell planner. No device, no simulator match — seconds to run.

    python tools/test_cell_planner.py

Checks the three things that were wrong and are invisible from a win/loss column:

1. the snapshot hand is the LIVE hand, slot for slot (otherwise the rollout scores another card);
2. the score contains the survivability term (the v6.8.0 device score did not);
3. no single-cell collapse: eight deck cards must produce eight distinct cells, and the legacy
   selection must reproduce the observed v6.8.0 behaviour (one cell) so the check is not vacuous.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "simlab"))

import royalesim

import sim as S
import runner as R
import search_core
from autoplay import cell_planner, live_state

FAILED = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILED.append(name)


def test_hand_matching():
    hand = ["Musketeer", "Knight", "Giant", "Arrows"]
    b = live_state.build([], [], 7.0, hand=hand)
    check("snapshot builds with the live hand", b is not None)
    if b is None:
        return
    import json
    st = json.loads(b.state_json())
    names = [S._cards_name(c) for c in st["players"][0]["hand"]]
    check("snapshot hand matches live hand order", names == hand, f"{names} vs {hand}")


def test_survivability_term():
    b = live_state.build([], [dict(card="Giant", tx=6.0, ty=10.0, hp=None)], 10.0,
                         hand=["Knight", "Archers", "Giant", "Minions"])
    check("survivability fixture builds", b is not None)
    if b is None:
        return
    blob = b.save()
    x, y = int(5.0 * S.TILE), int(4.0 * S.TILE)      # back cell: the Knight survives the horizon
    fixed = cell_planner._score(blob, 0, 0, x, y)
    legacy = cell_planner._legacy_score(blob, 0, 0, x, y)
    check("fixed score >= legacy score", fixed is not None and legacy is not None and fixed >= legacy,
          f"fixed={fixed:.1f} legacy={legacy:.1f}")
    check("survivability weight is 0.5", search_core.W_SURVIVAL == 0.5)
    check("the term actually moves the score", fixed is not None and legacy is not None
          and abs(fixed - legacy) > 0.0, f"delta={fixed - legacy:+.1f}")


def test_sim_search_uses_shared_roller():
    import search_policy
    check("sim search uses the shared score", issubclass(search_policy.Roller, search_core.Roller))


def _deck_cells():
    g = S.Sim(seed=0)
    v = R.View(g, 0)
    v.me["elixir"] = 10.0
    # Reuse the experiment's adapter so the test exercises exactly what the harness measures.
    sys.path.insert(0, os.path.join(ROOT, "simlab"))
    import exp6_cellsearch as E
    state = E.screen_state(v)
    cells = []
    cell_planner.reset_match()
    for card in S.OUR_DECK:
        state["hand"] = [dict(name=card, cost=S.card_info(card)["elixir"], slot=0)]
        cells.append((card,) + cell_planner.refine(state, 0, card, (250, 900)))
    return cells


def test_no_collapse():
    cells = _deck_cells()
    distinct = len({(x, y) for _, x, y in cells})
    check("8/8 distinct cells for the 8-card deck", distinct == len(S.OUR_DECK),
          f"{distinct}/{len(S.OUR_DECK)}: " + " ".join(f"{c}@{x},{y}" for c, x, y in cells))


def test_legacy_reproduces_collapse():
    old = cell_planner.LEGACY
    cell_planner.LEGACY = True
    try:
        cells = _deck_cells()
    finally:
        cell_planner.LEGACY = old
    distinct = len({(x, y) for _, x, y in cells})
    check("legacy selection collapses to one cell (matches the v6.8.0 log)", distinct == 1,
          f"{distinct} distinct")


if __name__ == "__main__":
    test_hand_matching()
    test_survivability_term()
    test_sim_search_uses_shared_roller()
    test_no_collapse()
    test_legacy_reproduces_collapse()
    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed: {', '.join(FAILED)}")
        raise SystemExit(1)
    print("all checks passed")
