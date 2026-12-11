"""Two silent failures found while reviewing a lost match (072609, 07:28, 1-3 in 110 s).

1. `_clear_result_screen` called `self.tap(x, y)`. Runner has no `tap` method - it has `tap_label` - so the call
   raised AttributeError, the surrounding `except Exception` printed "[stale] could not clear: ..." and returned
   False. The stale result screen was therefore never dismissed. Identical failure mode to the `st` NameError:
   an error path that was never executed in a test.

2. The cross-frame deploy retry moved the CARD select tap by 18 px and then repeated the board tap at exactly the
   same point. 18 px on a 800 px screen is the same tap, so a failed deploy failed again.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.runner as runner_mod  # noqa: E402
from autoplay.runner import Runner  # noqa: E402


class _Chan:
    def __init__(self):
        self.touches = []

    def touch(self, kind, x, y):
        self.touches.append((kind, x, y))


def _bare():
    r = object.__new__(Runner)
    r.ch = _Chan()
    return r


def test_clear_result_screen_actually_taps(monkeypatch):
    """The stale guard must clear the screen. Before the fix this returned False with an AttributeError."""
    r = _bare()
    monkeypatch.setattr(runner_mod.Runner, "snap", lambda self, *a, **k: None, raising=False)
    monkeypatch.setattr(runner_mod, "ocr", lambda path: [
        {"text": "確定", "x0": 480, "y0": 1190, "x1": 550, "y1": 1230},
    ], raising=False)
    monkeypatch.setattr(runner_mod.time, "sleep", lambda s: None)

    ok = r._clear_result_screen()

    assert ok is True, "stale screen was not cleared"
    assert r.ch.touches, "no tap was issued"
    assert all(t[1] for t in r.ch.touches), r.ch.touches
    # both a press and a release, at the button's centre
    assert len(r.ch.touches) == 2, r.ch.touches
    assert r.ch.touches[0][1] == 515 and r.ch.touches[0][2] == 1210


def test_runner_has_no_tap_method_so_the_old_call_could_never_work():
    assert not hasattr(Runner, "tap"), "Runner grew a tap() - the fix note above is now wrong"
    assert hasattr(Runner, "tap_label")


class _Chan:
    def __init__(self):
        self.touches = []

    def touch(self, kind, x, y):
        self.touches.append((kind, x, y))


def _runner_with_pending(target=(300, 700), tries=0):
    r = object.__new__(Runner)
    r.ch = _Chan()
    r._pending = {"slot": 2, "name": "Knight", "target": target, "x": 470, "tries": tries,
                  "low_conf": False, "cost": 3}
    r._pending_cost = {"Knight": 3}
    r._pre_elixir = 6.0
    r.played_by = {"elixir": 0, "hand": 0, "unknown": 0, "retried": 0, "gaveup": 0}
    r._slot_failed = {}
    r._slot_used = {}
    r._fails = {}
    r._card_rest = {}
    r._slot_rest = {}
    r._slot_need = {}
    r._name_need = {}
    r._open_margin = lambda: 0.0
    return r


def test_deploy_retry_actually_moves_the_taps():
    """Behavioural, not a text grep: the retry must land on DIFFERENT pixels than the attempt that just failed.

    Mutation-checked: setting the jitter to 0 (the same no-op that shipped) makes this fail.
    """
    r = _runner_with_pending(target=(300, 700))
    st = {"hand": [{"slot": 2, "name": "Knight"}], "elixir": 6.0}   # nothing spent, card still in hand
    r._verify_pending(st)

    assert r.played_by["retried"] == 1, r.played_by
    card_taps = [t for t in r.ch.touches if t[2] == 1190]
    board_taps = [t for t in r.ch.touches if t[2] != 1190]
    assert card_taps and board_taps, r.ch.touches

    card_x = card_taps[0][1]
    board_x, board_y = board_taps[0][1], board_taps[0][2]
    assert card_x != 470, f"card retry reused the failed x: {card_x}"
    assert abs(card_x - 470) >= 40, f"card retry moved only {abs(card_x-470)}px - a no-op on an 800px screen"
    assert (board_x, board_y) != (300, 700), f"board retry reused the failed point: {(board_x, board_y)}"
    assert abs(board_x - 300) >= 20 and abs(board_y - 700) >= 20, (board_x, board_y)

    # and the stored pending must carry the NEW point, so a later retry cannot repeat the old one
    assert r._pending is not None and r._pending["target"] == (board_x, board_y), r._pending


def test_second_failure_gives_up_instead_of_repeating():
    r = _runner_with_pending(target=(300, 700), tries=1)
    st = {"hand": [{"slot": 2, "name": "Knight"}], "elixir": 6.0}
    r._verify_pending(st)
    assert r.played_by["retried"] == 0, "retried twice with the same card"
    assert not r.ch.touches, r.ch.touches
