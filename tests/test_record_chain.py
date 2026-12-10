"""Recording must chain past the 180 s adb cap.

The docstring claimed "180 s per file, chained", but `_rec_n` was set to 1 and never incremented, and
`_record_stop` pulled exactly one segment. Measured on the 2026-12-10 block: 45 of 45 clips were exactly 180 s,
no `_2` segment existed anywhere, and matches ran 172-200 s - so every overtime ending was cut off. Those are the
endings worth reviewing first.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import autoplay.runner as runner_mod  # noqa: E402
from autoplay.runner import Runner  # noqa: E402


class _FakeProc:
    """Stands in for a screenrecord process: it 'finishes' when released."""

    _all = []

    def __init__(self, args):
        self.args = args
        self.done = False
        _FakeProc._all.append(self)

    def wait(self, timeout=None):
        # block until release() is called from the test thread
        while not self.done:
            import time
            time.sleep(0.005)
        return 0


def _bare():
    r = object.__new__(Runner)
    r._rec_files = []
    return r


def test_recording_chains_a_second_and_third_segment(monkeypatch):
    spawned = []

    def fake_spawn(tag, n):
        p = _FakeProc([tag, n])
        spawned.append(n)
        return p

    monkeypatch.setattr(Runner, "_spawn_recorder", lambda self, tag, n: fake_spawn(tag, n))
    r = _bare()
    r._record_start("213000")
    assert spawned == [1], spawned

    # first segment hits the 180 s cap -> the chain must start segment 2 on its own
    _FakeProc._all[0].done = True
    for _ in range(200):
        if len(spawned) >= 2:
            break
        import time
        time.sleep(0.01)
    assert spawned == [1, 2], f"chain did not continue past the 180 s cap: {spawned}"

    # and a third, because a match can run 200 s
    _FakeProc._all[1].done = True
    for _ in range(200):
        if len(spawned) >= 3:
            break
        import time
        time.sleep(0.01)
    assert spawned == [1, 2, 3], spawned
    assert r._rec_n == 3

    # stopping must not spawn a fourth
    r._rec_stopping = True
    _FakeProc._all[-1].done = True
    import time
    time.sleep(0.05)
    assert spawned == [1, 2, 3], f"spawned a segment after stop was requested: {spawned}"


def test_stop_pulls_every_segment_that_was_recorded(monkeypatch):
    """After a chained match, _record_stop must pull rec_<tag>_1 .. _rec_n, not just segment 1."""
    calls = []

    def fake_run(args, **kw):
        calls.append(list(args))
        return type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    monkeypatch.setattr(runner_mod.subprocess, "run", fake_run)
    r = _bare()
    r._rec_n = 3                      # a 200 s match: three segments
    r._rec_stopping = True
    r._rec_proc = _FakeProc(["tag", 3])
    r._rec_proc.done = True
    r._rec_thread = type("T", (), {"join": lambda self, timeout=None: None})()
    r._record_stop("213001")

    pulled = [c[-2] for c in calls if "pull" in c]      # adb pull REMOTE LOCAL
    assert pulled == ["/sdcard/rec_213001_1.mp4", "/sdcard/rec_213001_2.mp4", "/sdcard/rec_213001_3.mp4"], pulled
