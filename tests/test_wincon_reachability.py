"""Regression test: the ladder win condition must be reachable at 1x elixir.

The defect (measured 2026-12-18, reproduced in tools/push_starvation.py): v9.12 sets
cycle_at=5.0 and giant_min_elixir=9.0, so the bot spends the bar on a cheap card before it can
ever reach the elixir the Giant needs. Replaying the shipping `decide()` at 1x gave **zero**
win-condition pushes in a 3-minute match, and the live logs agreed: the Giant was played in
1.5% of deploys and 46 of 76 matches made no win-condition push at all.

The test asserts the mechanism, not a magic number: a ladder strategy whose win condition can
never be afforded is a broken arm, and it must not be able to regress silently again.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from autoplay import engine                      # noqa: E402
from autoplay.strategy import REGISTRY           # noqa: E402

REGEN_1X = 2.8
TOWERS = {
    "enemy_towers": [{"side": "enemy", "x": 216, "y": 176, "w": 82},
                     {"side": "enemy", "x": 610, "y": 175, "w": 82}],
    "our_towers": [{"side": "ours", "x": 216, "y": 838, "w": 80},
                   {"side": "ours", "x": 610, "y": 838, "w": 80}],
    "towers": [],
}
DECK = [("Giant", 5), ("Musketeer", 4), ("Archers", 3), ("Minions", 3),
        ("Spear Goblins", 2), ("Goblins", 2), ("Mini P.E.K.K.A", 4), ("Fireball", 4)]


def _hand(cards):
    return [{"slot": i + 1, "name": n, "cost": c, "conf": 0.9, "margin": 0.30}
            for i, (n, c) in enumerate(cards)]


def _replay(strategy, seconds=180, mult=1.0):
    """Replay decide() second by second. Returns (pushes, deploys)."""
    engine._HOLD["start"] = None
    engine._HOLD["last"] = 0.0
    engine._LAST["t"] = -999.0
    engine._LAST["name"] = ""
    engine._LOWCONF["slot"] = None
    engine._LOWCONF["t"] = -999.0
    e = 5.0
    pushes = 0
    deploys = 0
    for t in range(seconds):
        hand = _hand(DECK[t // 20 % 2: (t // 20 % 2) + 4] or DECK[:4])
        state = dict(elixir=e, hand=hand, enemy_units=[], threats=[], all_units=[],
                     elapsed=float(t), elixir_mult=mult, **TOWERS)
        d = engine.decide(state, strategy)
        if d:
            deploys += 1
            if d.get("reason", "").startswith("PUSH"):
                pushes += 1
            e -= float(d.get("card", {}).get("cost", 0) or 0)
        e = min(10.0, e + mult / REGEN_1X)
    return pushes, deploys


def test_ladder_win_condition_is_reachable_at_1x_elixir():
    """v13.0 must be able to spend the win condition in a normal (1x) match."""
    s = REGISTRY["13.0"]
    pushes, deploys = _replay(s)
    assert deploys > 10, f"the arm deploys almost nothing ({deploys}), which is the idling failure"
    assert pushes > 0, ("the ladder win condition is unreachable at 1x elixir - the Giant can never "
                        "be afforded, so the deck can only cycle and defend")


def test_v912_defect_is_reproducible_as_the_control():
    """Guard the premise: if v9.12 ever starts reaching 9 elixir, this control stops being a control.

    Not a failure of the fix - it says the reproduction has gone stale and the test above should be
    re-based on a new measurement.
    """
    pushes, _ = _replay(REGISTRY["9.12"])
    assert pushes == 0, ("v9.12 now reaches its win condition at 1x elixir; the v13.0 defect "
                         "analysis and docs/UPGRADE-REVIEW-2026-12-18.md need re-basing")


def test_hold_budget_is_a_strategy_field_not_a_constant():
    """The bank length must be tunable per arm, or the next threshold change repeats the defect."""
    assert hasattr(REGISTRY["9.12"], "wincon_hold_budget")
    assert REGISTRY["13.0"].wincon_hold_budget > REGISTRY["9.12"].wincon_hold_budget
