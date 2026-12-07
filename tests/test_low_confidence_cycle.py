import autoplay.engine as engine
from autoplay.strategy import REGISTRY


HAND = [
    {"slot": 1, "name": "Archers", "cost": 3, "ready": True, "amb": True, "conf": 0.1},
    {"slot": 2, "name": "Musketeer", "cost": 4, "ready": True, "amb": True, "conf": 0.1},
    {"slot": 3, "name": "Minions", "cost": 3, "ready": True, "amb": True, "conf": 0.1},
    {"slot": 4, "name": "Giant", "cost": 5, "ready": True, "amb": True, "conf": 0.1},
]


def state(gap=0.05):
    return {
        "elixir": 8.0,
        "hand": [dict(h) for h in HAND],
        "elapsed": 60.0,
        "hand_gap": gap,
        "threats": [],
        "enemy_units": [],
        "all_units": [],
        "enemy_towers": [],
        "our_towers": [],
    }


def reset():
    engine._LANE["flip"] = 0
    engine._LOWCONF["slot"], engine._LOWCONF["t"] = None, -1e9
    engine._LASTDEPLOY["name"], engine._LASTDEPLOY["t"] = None, -1e9
    engine._RECENT.clear()
    engine._MEMT["last"] = -1e9
    engine._RATE["log"].clear()
    engine._HOLD["start"], engine._HOLD["last"] = None, 0.0
    engine._LAST["name"], engine._LAST["t"] = None, -1e9


def test_v94_is_registered_and_v93_preserves_identity_policy():
    assert REGISTRY["9.4"].low_confidence_cycle is True
    assert REGISTRY["9.3"].low_confidence_cycle is False


def test_low_gap_uses_slot_cycle_and_rotates():
    reset()
    s = REGISTRY["9.4"]
    st = state()
    first = engine.decide(st, s)
    assert first is not None
    assert first["reason"].startswith("LOW-CONF CYCLE")
    first_slot = first["card"]["slot"]
    st["elapsed"] += 3.0
    second = engine.decide(st, s)
    assert second is not None
    assert second["reason"].startswith("LOW-CONF CYCLE")
    assert second["card"]["slot"] != first_slot


def test_low_gap_still_answers_a_threat():
    reset()
    st = state()
    threat = {"side": "enemy", "x": 390, "y": 800, "w": 60, "h": 10, "air": False}
    st["enemy_units"] = [threat]
    st["threats"] = [threat]
    st["all_units"] = [threat]
    d = engine.decide(st, REGISTRY["9.4"])
    assert d is not None
    assert d["reason"].startswith("DEFEND LOW-CONF")
    assert d["target"][0] == 390
    assert d["target"][1] >= 800


def test_low_gap_avoids_slot_learned_to_refuse():
    reset()
    st = state()
    st["low_conf_blocked_slots"] = [1, 2]
    d = engine.decide(st, REGISTRY["9.4"])
    assert d is not None
    assert d["card"]["slot"] in (3, 4)
    assert d["card"]["low_conf"] is True


def test_committed_hand_keeps_normal_policy():
    reset()
    st = state(gap=0.8)
    for h in st["hand"]:
        h["amb"] = False
        h["conf"] = 0.8
    threat = {"side": "enemy", "x": 400, "y": 800, "w": 60, "h": 10, "air": False}
    st["enemy_units"] = [threat]
    st["threats"] = [threat]
    st["all_units"] = [threat]
    st["our_towers"] = [{"side": "ours", "x": 200, "y": 838, "w": 83},
                        {"side": "ours", "x": 600, "y": 838, "w": 83}]
    st["enemy_towers"] = [{"side": "enemy", "x": 200, "y": 180, "w": 83},
                          {"side": "enemy", "x": 600, "y": 180, "w": 83}]
    d = engine.decide(st, REGISTRY["9.4"])
    assert d is not None
    assert d["reason"].startswith("DEFEND")
