"""A confirmed play must be written to disk, not just counted.

The hand labeller failed twice because it had to infer which tile left the hand: success was never logged, only
`[deploy] ... no spend` failures were. These tests pin the record that removes the inference - slot, card, cost,
elixir drop, match-relative time - so a dataset can be built from evidence.
"""
import json
import os

from autoplay.runner import Runner


def _runner(tmp_path):
    r = Runner.__new__(Runner)          # no device, no __init__
    r._t0 = 0.0
    r._dump_dir = None
    r._cwd = str(tmp_path)
    return r


def test_confirmed_play_is_recorded_with_slot_card_cost_and_drop(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    r = _runner(tmp_path)
    r._log_deploy("elixir", {"slot": 3, "name": "Musketeer", "cost": 4}, 4.1)

    path = tmp_path / "runs" / "deploys" / "deploys.jsonl"
    assert path.exists(), "a confirmed play must leave a record"
    rec = json.loads(path.read_text().strip())
    assert rec["slot"] == 3 and rec["card"] == "Musketeer" and rec["cost"] == 4
    assert rec["elixir_drop"] == 4.1
    assert rec["confirmed_by"] == "elixir"
    assert "t" in rec


def test_record_lands_beside_the_frames_when_dumping(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    r = _runner(tmp_path)
    r._dump_dir = str(tmp_path / "frames" / "120000")
    os.makedirs(r._dump_dir)
    r._log_deploy("hand", {"slot": 1, "name": "Goblins", "cost": 2}, None)

    rec = json.loads((tmp_path / "frames" / "120000" / "deploys.jsonl").read_text().strip())
    assert rec["card"] == "Goblins"
    assert rec["elixir_drop"] is None


def test_record_is_appended_not_overwritten(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    r = _runner(tmp_path)
    r._log_deploy("elixir", {"slot": 1, "name": "Archers", "cost": 3}, 3.0)
    r._log_deploy("elixir", {"slot": 2, "name": "Giant", "cost": 5}, 5.0)

    lines = (tmp_path / "runs" / "deploys" / "deploys.jsonl").read_text().strip().splitlines()
    assert len(lines) == 2
    assert [json.loads(x)["card"] for x in lines] == ["Archers", "Giant"]


def test_logging_never_raises(tmp_path, monkeypatch):
    """A logging failure must not abort a match: this sits inside the deploy confirmation path."""
    monkeypatch.chdir(tmp_path)
    r = _runner(tmp_path)
    r._log_deploy("elixir", object(), 1.0)          # hostile payload, no .get
    assert True
