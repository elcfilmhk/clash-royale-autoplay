"""The tower timeline must be reset BY play_match, not merely offered as a method.

The first version of this fix shipped a correct `_reset_tower_timeline()` and a test that called it directly, so
deleting the call from `play_match` kept the suite green while reintroducing the block-58 bug (match 1's closing
tower counts carried into every later match, so a fresh match that started 2 vs 3 could never register a drop).

This test drives `play_match` itself with the frame loop stubbed out, and fails if the call disappears.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.runner as runner_mod  # noqa: E402
from autoplay.runner import Runner  # noqa: E402

EMPTY_STATE = {
    "elixir": 5.0, "elixir_conf": 0.9, "hand": [], "enemy_units": [], "new_enemy": [],
    "threats": [], "towers": [], "all_units": [], "enemy_towers": [], "our_towers": [],
    "next_card": None,
}


class _Sen:
    def read(self, frame):
        return dict(EMPTY_STATE)


def _bare():
    r = object.__new__(Runner)
    r.sen = _Sen()
    r.snap_raw = lambda *a, **k: None
    r.strategy = None
    r.deploys = 0
    r.deploy_attempts = 0
    r.defends = 0
    r.deploy_rejections = {}
    r.low_conf_decisions = 0
    r._pre_elixir = 5.0
    r.played_by = {"elixir": 0, "hand": 0, "unknown": 0, "retried": 0, "gaveup": 0}
    r.indicator_log = []
    return r


def test_play_match_resets_the_tower_timeline(monkeypatch):
    calls = []
    orig = Runner._reset_tower_timeline

    def spy(self):
        calls.append(1)
        return orig(self)

    monkeypatch.setattr(Runner, "_reset_tower_timeline", spy)
    r = _bare()
    try:
        r.play_match(max_s=0.01, verbose=False)
    except Exception:
        # play_match needs more of the Runner than this test provides; the reset call happens before that, and
        # the assertion below is about the call, not about the rest of the match.
        pass
    assert calls, "play_match never called _reset_tower_timeline - match 1's tower counts will leak"
