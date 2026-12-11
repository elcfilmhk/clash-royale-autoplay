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


def test_deploy_retry_moves_both_the_card_and_the_board_tap():
    """Read the retry block: it must offset the card by more than a rounding error and jitter the target."""
    src = open(os.path.join(os.path.dirname(__file__), "..", "autoplay", "runner.py")).read()
    i = src.index("alt_x = nominal_x")
    block = src[i:i + 900]
    assert "(45 if" in block, "card retry offset went back to a no-op size"
    assert "retry_target" in block, "board tap is not jittered on retry"
    assert "self.ch.touch(1, retry_target[0], retry_target[1])" in block
