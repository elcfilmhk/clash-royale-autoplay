"""A block must survive an event popover.

On 2026-12-11 the 17:55 block ended at match 21 of 50. Every later attempt logged "could not start a battle": an
event popover (百發百中 / 領取獎勵 / 關閉) sat over the lobby and ensure_lobby spent all 14 tries on it. Taps are the
first answer; a relaunch is what works when the overlay is not a dialog the label taps can clear.

This test pins that ensure_lobby relaunches when the tap loop fails, and that a successful second look still
returns "battle".
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.runner as runner_mod  # noqa: E402
from autoplay.runner import Runner  # noqa: E402


class _Sen:
    def read(self, img):
        return {}


def _bare():
    r = object.__new__(Runner)
    r.sen = _Sen()
    r.snap = lambda *a, **k: None
    r._in_battle = lambda st: False
    r.read_result = lambda: (None, None)
    r.dismiss = lambda: None
    r.tap_label = lambda *a: False
    r.d = type("D", (), {"click": lambda self, x, y: None})()
    r._searching = lambda: False
    return r


def test_ensure_lobby_relaunches_when_taps_fail(monkeypatch):
    calls = []
    r = _bare()
    monkeypatch.setattr(Runner, "_relaunch_app", lambda self: calls.append(1))
    monkeypatch.setattr(runner_mod.time, "sleep", lambda s: None)

    assert r.ensure_lobby(tries=2) == "unknown"
    assert calls == [1], f"ensure_lobby never tried a relaunch: {calls}"


def test_ensure_lobby_returns_battle_when_the_relaunch_fixes_it(monkeypatch):
    r = _bare()
    state = {"n": 0}

    def fake_in_battle(st):
        state["n"] += 1
        return state["n"] > 2          # false during the tap loop, true after the relaunch

    r._in_battle = fake_in_battle
    monkeypatch.setattr(Runner, "_relaunch_app", lambda self: None)
    monkeypatch.setattr(runner_mod.time, "sleep", lambda s: None)

    assert r.ensure_lobby(tries=1) == "battle"
