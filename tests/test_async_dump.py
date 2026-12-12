"""The frame dump must never run on the decision path.

Measured 2026-12-13: the dumped block went 8W-22L (26.7%) against 14W-16L (46.7%) for the control that differed
only by CRA_DUMP. Intervals overlap (p~0.11), so that pair does not prove causation - but the save sat inside
snap(), which every decision reads through, so the instrument could change what it measures. These tests pin the
property that removes the confounder: _dump() only enqueues, the write happens on a worker thread.
"""
import os
import queue
import threading
import time

import numpy as np

from autoplay.runner import Runner


def _rq():
    r = Runner.__new__(Runner)          # no device, no __init__
    r._dump_dir = "/tmp/cra_dump_test"
    r._dump_n = 0
    r._dump_q = queue.Queue(maxsize=4)
    return r


def test_dump_enqueues_without_writing(monkeypatch, tmp_path):
    monkeypatch.setenv("CRA_DUMP", "1")
    r = _rq()
    r._dump_dir = str(tmp_path)
    frame = np.zeros((1340, 800, 3), dtype=np.uint8)
    r._dump(frame)
    assert r._dump_q.qsize() == 1
    assert list(tmp_path.iterdir()) == []          # nothing on disk yet: it is the worker's job
    assert r._dump_n == 1


def test_worker_writes_the_queued_frame(monkeypatch, tmp_path):
    monkeypatch.setenv("CRA_DUMP", "1")
    r = _rq()
    r._dump_dir = str(tmp_path)
    t = threading.Thread(target=r._dump_worker, args=(r._dump_q,), daemon=True)
    t.start()
    r._dump(np.full((1340, 800, 3), 7, dtype=np.uint8))
    r._dump_q.put(None)                            # stop the worker
    t.join(timeout=5)
    jpgs = [p for p in tmp_path.iterdir() if p.suffix == ".jpg"]
    assert len(jpgs) == 1
    # The manifest is what lets a frame be joined to the decision log: without it every dumped frame is unlabelled.
    man = tmp_path / "manifest.jsonl"
    assert man.exists() and '"t"' in man.read_text()


def test_full_queue_drops_instead_of_blocking(monkeypatch, tmp_path):
    monkeypatch.setenv("CRA_DUMP", "1")
    r = _rq()
    r._dump_dir = str(tmp_path)
    frame = np.zeros((16, 16, 3), dtype=np.uint8)
    t0 = time.time()
    for _ in range(50):                            # far more than maxsize, no worker draining
        r._dump(frame)
    assert time.time() - t0 < 1.0                  # must not block on a stuck writer
    assert getattr(r, "_dump_dropped", 0) == 50 - 4
