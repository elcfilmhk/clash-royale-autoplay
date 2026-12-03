"""Smoke-test every registered strategy against a synthetic battle state.

Cheap insurance. Two versions crashed on their first decision in the live run (a `self.` reference inside a
module-level function) and the failure only surfaced after the tablet had already queued a match. This calls
`decide()` for every strategy with a plausible state and asserts the result is either None or a sane
(card, target) pair inside the screen.

    python tools/smoke_strategies.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from autoplay import engine                      # noqa: E402
from autoplay.cards import DECK                  # noqa: E402
from autoplay.strategy import REGISTRY           # noqa: E402

HAND = [{"slot": i + 1, "name": c[0], "cost": c[1], "conf": 0.9} for i, c in enumerate(DECK[:4])]
TOWERS = {"enemy_towers": [{"side": "enemy", "x": 216, "y": 176, "w": 82},
                           {"side": "enemy", "x": 610, "y": 175, "w": 41}],
          "our_towers": [{"side": "ours", "x": 216, "y": 838, "w": 80},
                         {"side": "ours", "x": 610, "y": 838, "w": 80}],
          "towers": []}
STATES = {
    "empty board, 9 elixir": dict(elixir=9.0, hand=HAND, enemy_units=[], threats=[], all_units=[]),
    "threat in our half": dict(elixir=7.0, hand=HAND,
                               enemy_units=[{"side": "enemy", "x": 380, "y": 760, "w": 64, "h": 10, "air": False}],
                               threats=[{"side": "enemy", "x": 380, "y": 760, "w": 64, "h": 10, "air": False}],
                               all_units=[]),
    "two clustered enemies": dict(elixir=8.0, hand=HAND,
                                  enemy_units=[{"side": "enemy", "x": 500, "y": 700, "w": 20},
                                               {"side": "enemy", "x": 520, "y": 706, "w": 18}],
                                  threats=[], all_units=[]),
    "starved": dict(elixir=2.0, hand=HAND, enemy_units=[], threats=[], all_units=[]),
}

failures = 0
for key in sorted(REGISTRY):
    s = REGISTRY[key]
    for label, base in STATES.items():
        st = dict(base)
        st.update({k: v for k, v in TOWERS.items()})
        try:
            act = engine.decide(st, s)
        except Exception as e:
            print(f"FAIL {s.version:6} [{label}] decide() raised {type(e).__name__}: {e}")
            failures += 1
            continue
        if act is None:
            continue
        x, y = act["target"]
        if not (0 <= x <= 800 and 0 <= y <= 1340):
            print(f"FAIL {s.version:6} [{label}] target off-screen: {act['target']}")
            failures += 1
        elif not act.get("card"):
            print(f"FAIL {s.version:6} [{label}] no card in action: {act}")
            failures += 1

print(f"\n{len(REGISTRY)} strategies x {len(STATES)} states — {failures} failure(s)")
sys.exit(1 if failures else 0)
