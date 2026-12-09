"""Attack deploys must land near the river, not behind our own towers.

Measured over 1,991 deploys in one block:

    ATTACK-FLOOR  n=87  median y=950   <- behind our towers
    PUSH          n=15  median y=781
    CYCLE         n=424 median y=781
    DEFEND        n=383 median y=844
    COMBO         n=101 median y=495   <- across, on their side

with `river_y = 520`. So 93% of everything the bot placed sat on its own half, and the two branches that are
supposed to attack were the worst: the win condition was spawned at the back and had to walk the whole arena.
That is why blocks spend 109-116% of generated elixir and still lose 0-1 towers.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.engine import decide  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


def state(elixir=9.9):
    hand = [{"name": "Giant", "cost": 5, "slot": 0, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
            {"name": "Archers", "cost": 3, "slot": 1, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
            {"name": "Minions", "cost": 3, "slot": 2, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
            {"name": "Cannon", "cost": 3, "slot": 3, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False}]
    return {"elixir": elixir, "hand": hand, "threats": [], "all_units": [], "elapsed": 40.0,
            "towers": [], "enemy_towers": [], "our_towers": [], "enemy_units": [], "new_enemy": None}


def test_v98_attack_floor_targets_the_bridge_not_our_back():
    d = decide(state(), REGISTRY["9.8"])
    assert d is not None and d["reason"].startswith("ATTACK-FLOOR"), d
    y = d["target"][1]
    assert 500 <= y <= 620, f"attack target y={y} is not at the bridge"
    assert y < 800, "must not sit behind our own towers"


def test_v96_is_kept_unchanged_for_comparison():
    """The old target stays on the record: y=950 is what every block up to now played with."""
    assert REGISTRY["9.6"].giant_target_y == 950


def test_v98_target_is_on_our_side_of_the_river():
    s = REGISTRY["9.8"]
    assert s.giant_target_y > s.river_y, "deploying on their side is illegal unless a tower has fallen"
    assert s.giant_target_y - s.river_y <= 60, "should be at the bridge, not mid-field"


def test_v98_differs_from_v96_only_in_the_target():
    a = {k: v for k, v in vars(REGISTRY["9.6"]).items() if not k.startswith("_")}
    b = {k: v for k, v in vars(REGISTRY["9.8"]).items() if not k.startswith("_")}
    changed = {k for k in a if a[k] != b.get(k)}
    assert changed == {"version", "name", "notes", "giant_target", "giant_target_y"}, changed
