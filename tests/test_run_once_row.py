"""run_once must build a result row without a device.

PR #13 added `res["next_card"] = st.get("next_card")` to `run_once`, where `st` does not exist - that name is
local to `play_match`. Every match crashed with `NameError: name 'st' is not defined` AFTER the game had already
been played, so three queued blocks played a match each, recorded nothing, and reported "0 results".

The unit tests passed because none of them executed `run_once`. This one does, with the device calls stubbed.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.runner as runner_mod  # noqa: E402
from autoplay.runner import Runner  # noqa: E402
from autoplay.strategy import REGISTRY  # noqa: E402


def _bare_runner():
    """Instance without __init__ (which opens ADB and FastChannel)."""
    r = object.__new__(Runner)
    r.strategy = REGISTRY["9.4"]
    r.deploys = 12
    r.deploy_attempts = 14
    r.deploy_rejections = {"card_rest": 1, "slot_rest": 0, "learned_floor": 0,
                           "slot_floor": 0, "affordability_margin": 0, "selection_failed": 0}
    r.low_conf_decisions = 3
    r.defends = 5
    r._last_match_s = 150.0
    r._last_state = {"next_card": {"name": "Giant", "conf": 0.51, "margin": 0.11}}
    r.ensure_lobby = lambda: "battle"
    r.play_match = lambda *a, **k: "log"
    r.read_result = lambda: ({"verdict": "win", "basis": "banner", "trophy_delta": "+29",
                              "gold_top": 0, "gold_bottom": 1}, None)
    return r


def test_run_once_returns_a_row_with_provenance(tmp_path, monkeypatch):
    monkeypatch.setattr(runner_mod, "RESULT_LOG", str(tmp_path / "results.jsonl"))
    monkeypatch.delenv("CRA_RECORD", raising=False)
    monkeypatch.setattr(runner_mod.time, "sleep", lambda *_a: None)

    res = _bare_runner().run_once(max_s=200)

    assert res is not None, "run_once returned nothing"
    assert res["verdict"] == "win"
    assert res["build"], "row has no build stamp"
    assert res["ts"], "row has no timestamp"
    assert res["next_card"]["name"] == "Giant", res.get("next_card")


def test_run_once_survives_a_missing_state(tmp_path, monkeypatch):
    """No battle state yet must not raise - it must record next_card as None."""
    monkeypatch.setattr(runner_mod, "RESULT_LOG", str(tmp_path / "results.jsonl"))
    monkeypatch.delenv("CRA_RECORD", raising=False)
    monkeypatch.setattr(runner_mod.time, "sleep", lambda *_a: None)

    r = _bare_runner()
    del r._last_state
    res = r.run_once(max_s=200)

    assert res is not None and res["next_card"] is None
