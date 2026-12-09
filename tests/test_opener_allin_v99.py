"""Every match was opening with a 9.9-elixir all-in at the bridge.

Measured across 25 matches of v9.8: `ATTACK-FLOOR` fired at a median **t = 1.9 s** with **9.9 elixir** in **24 of
25** matches. So the bot's first action of every single game was to spend its entire bar on a bridge push, leaving
0-2 elixir and nothing to answer the counter-push. That is the mechanism behind "the opponent takes the first
tower too easily": the opening attack funds it.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.engine import decide  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


def state(elapsed, elixir=9.9):
    hand = [{"name": "Giant", "cost": 5, "slot": 0, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
            {"name": "Archers", "cost": 3, "slot": 1, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
            {"name": "Cannon", "cost": 3, "slot": 2, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
            {"name": "Fireball", "cost": 4, "slot": 3, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False}]
    return {"elixir": elixir, "hand": hand, "threats": [], "all_units": [], "elapsed": elapsed,
            "towers": [], "enemy_towers": [], "our_towers": [], "enemy_units": [], "new_enemy": None}


def test_v98_still_all_ins_at_two_seconds():
    d = decide(state(2.0), REGISTRY["9.8"])
    assert d is not None and d["reason"].startswith("ATTACK-FLOOR"), d


def test_v99_refuses_the_opening_all_in():
    d = decide(state(2.0), REGISTRY["9.9"])
    assert d is None or not d["reason"].startswith("ATTACK-FLOOR"), d


def test_v99_still_pushes_once_the_opening_is_over():
    """The floor is gated, not removed: after 25 s it behaves exactly like v9.8."""
    d = decide(state(30.0), REGISTRY["9.9"])
    assert d is not None and d["reason"].startswith("ATTACK-FLOOR"), d


def test_v99_differs_from_v98_only_in_the_gate():
    a = {k: v for k, v in vars(REGISTRY["9.8"]).items() if not k.startswith("_")}
    b = {k: v for k, v in vars(REGISTRY["9.9"]).items() if not k.startswith("_")}
    changed = {k for k in a if a[k] != b.get(k)}
    assert changed == {"version", "name", "notes", "attack_floor_min_elapsed"}, changed
