"""Card-cycle memory: the flag must still do what it says, even though v9.1 ships it off.

v9.0's memory measured as a regression (4W-38L, deploys falling to 1.3-4.7/min) and v9.1 sets cycle_memory=0. The
code is kept because the idea is right - it is the hand reader that cannot support it - so it needs coverage that
does not depend on the live build being switched on. Otherwise the flag rots silently and the next attempt starts
from a broken assumption.

Run: pytest tests/test_cycle_memory.py -q
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.engine as engine  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402

HAND = [{"name": "Knight", "cost": 3}, {"name": "Archers", "cost": 3},
        {"name": "Minions", "cost": 3}, {"name": "Musketeer", "cost": 4}]


def state(elapsed=30.0, threats=()):
    return {
        "elixir": 10.0,
        "hand": [dict(h) for h in HAND],
        "elapsed": elapsed,
        "threats": list(threats),
        "all_units": [],
        "enemy_towers": [{"x": 200, "w": 1400}, {"x": 600, "w": 1400}],
        "our_units": [],
        "enemy_units": [],
        "units": [],
    }


def _reset_engine():
    """Every module-level dict engine.decide() carries between calls. Missing one makes tests order-dependent."""
    engine._RECENT.clear()
    engine._MEMT["last"] = -1e9
    engine._LASTDEPLOY["name"], engine._LASTDEPLOY["t"] = None, -1e9
    engine._RATE["log"].clear()
    engine._HOLD["start"], engine._HOLD["last"] = None, 0.0
    engine._LANE["flip"] = 0
    engine._LAST["name"], engine._LAST["t"] = None, -1e9


@pytest.fixture(autouse=True)
def clear_memory():
    _reset_engine()
    yield
    _reset_engine()


def play(strategy, st):
    d = engine.decide(st, strategy)
    return d["card"]["name"] if d else None


def test_memory_is_off_in_the_shipped_build():
    """v9.1 must actually disable it - the regression came from believing a flag was active."""
    assert REGISTRY["9.1"].cycle_memory == 0
    assert REGISTRY["9.0"].cycle_memory == 4


def test_blocked_card_is_not_replayed_when_an_alternative_exists():
    """One call: Knight is in the window and three other cards are available, so Knight must not be chosen.

    Only the first decision is asserted - after four plays the whole hand sits in the window and the documented
    reset kicks in, which is a different behaviour (covered by test_whole_hand_blocked_does_not_freeze_the_bot).
    """
    s = REGISTRY["9.0"]
    engine._RECENT.extend(["Giant", "Knight"])
    chosen = play(s, state())
    assert chosen is not None, "no card chosen even though three were legal"
    assert chosen != "Knight", f"Knight was inside the 2-card window but got played: {chosen}"


def test_memory_rotates_rather_than_repeating():
    """Four plays inside one memory window must be four different cards."""
    s = REGISTRY["9.0"]
    st = state()
    seen = []
    for _ in range(4):
        st["elapsed"] += 3.0
        chosen = play(s, st)
        if chosen:
            seen.append(chosen)
    assert len(set(seen)) == len(seen), f"the window repeated a card: {seen}"


def test_memory_clears_when_a_new_match_starts():
    """elapsed jumping backwards means a new game; a stale window must not deny the opening play."""
    s = REGISTRY["9.0"]
    st = state(elapsed=170.0)
    for _ in range(3):                       # build up a window that would block the opening play
        st["elapsed"] += 4.0
        play(s, st)
    assert len(engine._RECENT) >= 3, f"memory did not accumulate: {engine._RECENT}"
    st["elapsed"] = 1.0                      # new match
    chosen = play(s, st)
    assert chosen is not None, "the opening play of the new match was denied by the previous match's memory"
    assert len(engine._RECENT) == 1, f"memory did not reset on the new match: {engine._RECENT}"


def test_whole_hand_blocked_does_not_freeze_the_bot():
    """If every card in hand is 'in cooldown' the model has drifted; clearing beats standing still.

    This is the failure that cost 38 matches: the bot stopped playing and leaked elixir at cap.
    """
    s = REGISTRY["9.0"]
    engine._RECENT.extend([h["name"] for h in HAND])
    st = state()
    chosen = play(s, st)
    assert chosen is not None, "the bot froze with its entire hand in the memory window"
    assert len(engine._RECENT) <= 1, "memory should have been reset, not appended to"


def test_disabled_memory_never_blocks_anything():
    s = REGISTRY["9.1"]
    engine._RECENT.extend([h["name"] for h in HAND])
    st = state()
    chosen = play(s, st)
    assert chosen is not None, "cycle_memory=0 must not filter the hand"


def test_defence_still_fires_while_memory_is_warm():
    """A threat must be answered even when the hand is inside the memory window."""
    s = REGISTRY["9.0"]
    engine._RECENT.extend(["Knight", "Archers"])
    st = state(threats=[{"x": 400, "y": 800, "w": 60, "kind": "tank"}])
    st["all_units"] = [{"side": "theirs", "x": 400, "y": 800, "w": 60, "kind": "tank"}]
    chosen = play(s, st)
    assert chosen is not None, "no defender was chosen while a tank was on our side"


# --- multi-match behaviour on the SHIPPED config ------------------------------------------------
# Every other test here plays a single match on v9.0. The regression that cost a ladder block was
# cross-match: state left over from match 1 starved match 2 onwards. With the clock bug, the second
# match in a process produced ZERO decisions, not fewer - so a single-match test cannot see it.

def simulate_match(strategy, seconds=120.0, step=2.0, start_elixir=5.0):
    """Play one match against a faked clock. Returns how many cards were committed."""
    st = state(elapsed=0.0)
    st["elixir"] = start_elixir
    played = 0
    t = 0.0
    while t < seconds:
        t += step
        st["elapsed"] = t
        st["elixir"] = min(10.0, st["elixir"] + step / 2.8)      # 1 elixir per 2.8 s
        d = engine.decide(st, strategy)
        if d:
            played += 1
            st["elixir"] -= d["card"]["cost"]
    return played


@pytest.mark.parametrize("version", ["9.1", "9.0"])
def test_second_match_in_a_process_is_not_starved(version):
    """The shipped build must play match 2 as well as match 1 - this is the 4W-38L failure mode."""
    _reset_engine()
    s = REGISTRY[version]
    first = simulate_match(s)
    second = simulate_match(s)
    third = simulate_match(s)
    assert first >= 10, f"v{version}: fixture too weak, match 1 only committed {first} cards"
    assert second >= first * 0.8, (
        f"v{version}: match 2 collapsed - {second} deploys against {first} in match 1 "
        f"(cross-match state leaking between games)")
    assert third >= first * 0.8, f"v{version}: match 3 collapsed - {third} deploys vs {first}"


def test_shipped_build_does_not_starve_across_a_series():
    """A five-match series on the shipped config: no match may fall off a cliff."""
    _reset_engine()
    s = REGISTRY["9.1"]
    counts = [simulate_match(s) for _ in range(5)]
    assert min(counts) >= max(counts) * 0.8, f"deploy counts collapsed across the series: {counts}"
