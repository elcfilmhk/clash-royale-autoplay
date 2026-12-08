"""v9.6 spends a full elixir bar instead of holding it.

Two blocks of live data, split by tower damage:

    wins   : deploys 28.3  defends 5.8   (deploy:defend 4.87)
    losses : deploys 24.4  defends 8.1   (deploy:defend 3.00)

and the modal loss is 0-1 towers - a single-tower game lost while the bar sat near full. `attack_floor` exists
for exactly that case but fired 0 times in 48 matches on v9.4 because it was never enabled.

Confound, recorded here so it is not forgotten: defending more may be a CONSEQUENCE of losing. The test below
pins the mechanism (a full bar pushes when danger is low), not the causal claim.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from autoplay.engine import decide  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


def make_state(elixir=9.8, danger_width=50, across=False):
    hand = [
        {"name": "Giant", "cost": 5, "slot": 0, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Archers", "cost": 3, "slot": 1, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Cannon", "cost": 3, "slot": 2, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
        {"name": "Fireball", "cost": 4, "slot": 3, "ready": True, "conf": 0.6, "margin": 0.4, "amb": False},
    ]
    threats = [{"side": "enemy", "x": 300, "y": 700, "w": danger_width, "h": 8}] if danger_width else []
    units = [{"side": "ours", "x": 300, "y": 400, "w": 30, "h": 8}] if across else []
    return {"elixir": elixir, "hand": hand, "threats": threats, "all_units": units,
            "elapsed": 40.0, "towers": [], "enemy_towers": [], "our_towers": [],
            "enemy_units": threats, "new_enemy": None}


def test_v96_pushes_a_full_bar_with_only_a_minor_threat_visible():
    d = decide(make_state(elixir=9.8, danger_width=50), REGISTRY["9.6"])
    assert d is not None and d["reason"].startswith("ATTACK-FLOOR"), d


def test_v96_does_not_push_into_a_full_second_push():
    d = decide(make_state(elixir=9.8, danger_width=260), REGISTRY["9.6"])
    assert d is None or not d["reason"].startswith("ATTACK-FLOOR"), d


def test_v96_does_not_push_without_the_elixir():
    d = decide(make_state(elixir=6.0, danger_width=50), REGISTRY["9.6"])
    assert d is None or not d["reason"].startswith("ATTACK-FLOOR"), d


def test_v94_is_unchanged_so_the_arm_can_be_compared():
    assert REGISTRY["9.4"].attack_floor_enabled is False
    assert REGISTRY["9.6"].attack_floor_enabled is True


def test_v96_differs_from_v94_only_in_the_attack_floor():
    a = {k: v for k, v in vars(REGISTRY["9.4"]).items() if not k.startswith("_")}
    b = {k: v for k, v in vars(REGISTRY["9.6"]).items() if not k.startswith("_")}
    changed = {k for k in a if a[k] != b.get(k)}
    assert changed == {"version", "name", "notes", "attack_floor_enabled"}, changed
