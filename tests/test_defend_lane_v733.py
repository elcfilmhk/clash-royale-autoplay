"""v7.33 defend-nearest-first: lane key is nearest-to-our-tower instead of widest lane.

One-variable test: a wide but distant cluster on the left vs a single threat already at our
right tower. v7.28 (width) must answer left; v7.33 (nearest) must answer right. Other than the
lane choice, the two strategies are the same object (same fields except defend_lane_mode).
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


def state(threats):
    st = dict(elixir=8.0, hand=HAND, enemy_units=list(threats), threats=list(threats), all_units=[])
    st.update(TOWERS)
    return st


FAR_WIDE = [{"side": "enemy", "x": 200, "y": 500, "w": 40, "h": 10, "air": False},
            {"side": "enemy", "x": 240, "y": 520, "w": 40, "h": 10, "air": False}]
NEAR = [{"side": "enemy", "x": 600, "y": 780, "w": 20, "h": 10, "air": False}]


def test_one_field_diff():
    a, b = REGISTRY["7.28"], REGISTRY["7.33"]
    da = {k: v for k, v in vars(a).items() if not k.startswith("_")}
    db = {k: v for k, v in vars(b).items() if not k.startswith("_")}
    diff = sorted(k for k in set(da) | set(db) if da.get(k) != db.get(k))
    assert diff == ["defend_lane_mode", "name", "notes", "version"], diff
    assert a.defend_lane_mode == "width" and b.defend_lane_mode == "nearest"


def test_width_picks_wider_lane():
    act = engine.decide(state(FAR_WIDE + NEAR), REGISTRY["7.28"])
    assert act and act["card"], act
    assert act["target"][0] < 400, act           # left lane (width 80 > 20)


def test_nearest_picks_nearer_lane():
    act = engine.decide(state(FAR_WIDE + NEAR), REGISTRY["7.33"])
    assert act and act["card"], act
    assert act["target"][0] > 400, act           # right lane (y 780 > 520)


def test_single_lane_unchanged():
    for key in ("7.28", "7.33"):
        act = engine.decide(state(NEAR), REGISTRY[key])
        assert act and act["card"] and act["target"][0] > 400, (key, act)
