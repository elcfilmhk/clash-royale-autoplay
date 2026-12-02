"""
Persistent u2 jsonrpc channel + absolute-touch gesture primitives.

Why: every u2 RPC opens a fresh TCP connection through `adb forward`
(uiautomator2/core.py:159 AdbHTTPConnection.connect -> device.create_connection)
and costs 250-430 ms. A 10-move gesture therefore costs ~1.2 s, which makes a
"slow drag" impossible to keep under a game tick. One kept-alive connection
removes the per-event connection cost.

Measured on SM-X115 / Android 15.
"""

import http.client
import itertools
import json
import socket
import time

import adbutils


class FastChannel:
    """A single long-lived HTTP connection to the on-device u2 server."""

    def __init__(self, serial, port=9008, timeout=10.0, verbose=False):
        self.serial = serial
        self.port = port
        self.timeout = timeout
        self.verbose = verbose
        self.dev = adbutils.adb.device(serial)
        self._ids = itertools.count(1)
        self._conn = None
        self.reconnects = 0

    # -- connection -------------------------------------------------------
    def connect(self):
        self.close()
        sock = self.dev.create_connection(adbutils.Network.TCP, self.port)
        sock.settimeout(self.timeout)
        conn = http.client.HTTPConnection("localhost", self.port, timeout=self.timeout)
        conn.sock = sock          # inject the adb-forwarded socket
        self._conn = conn

    def close(self):
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *a):
        self.close()

    # -- rpc --------------------------------------------------------------
    def call(self, method, params, retries=2):
        payload = json.dumps({"jsonrpc": "2.0", "id": next(self._ids),
                              "method": method, "params": params})
        for attempt in range(retries + 1):
            if self._conn is None:
                self.connect()
            try:
                self._conn.request("POST", "/jsonrpc/0", payload,
                                   {"Content-Type": "application/json",
                                    "Accept-Encoding": "", "User-Agent": "hermes-fast"})
                resp = self._conn.getresponse()
                body = resp.read()
                if resp.status != 200:
                    raise RuntimeError(f"HTTP {resp.status}: {body[:120]!r}")
                data = json.loads(body)
            except (http.client.HTTPException, OSError, RuntimeError) as e:
                # stale keep-alive socket: reconnect once and retry
                self.reconnects += 1
                self.close()
                if attempt == retries:
                    raise
                if self.verbose:
                    print(f"    reconnect after {type(e).__name__}: {e}")
                time.sleep(0.4)
                continue
            if isinstance(data, dict) and "error" in data:
                raise RuntimeError(f"rpc error: {data['error'].get('message')}")
            return data.get("result")

    # -- the only two RPCs a gesture layer needs --------------------------
    def touch(self, action, x, y, meta=0):
        """action: 0=DOWN, 1=UP, 2=MOVE, 3=CANCEL. Server keeps mDownTime."""
        return self.call("injectInputEvent", [action, float(x), float(y), meta])

    def press_key(self, keycode):
        return self.call("pressKeyCode", [keycode])


DOWN, UP, MOVE, CANCEL = 0, 1, 2, 3


# -- gesture primitives ---------------------------------------------------

def tap(ch, x, y, hold_ms=0):
    if hold_ms <= 0:
        return ch.call("click", [int(x), int(y)])
    return ch.call("click", [int(x), int(y), int(hold_ms)])


def stream(ch, points, gap=0.0, up_at_end=True):
    """One continuous gesture through N points. Returns per-event wall times."""
    if not points:
        raise ValueError("no points")
    times = []
    t0 = time.perf_counter()
    ch.touch(DOWN, *points[0])
    times.append(time.perf_counter() - t0)
    for p in points[1:]:
        if gap:
            deadline = time.perf_counter() + gap
        t = time.perf_counter()
        ch.touch(MOVE, *p)
        times.append(time.perf_counter() - t)
        if gap:
            while time.perf_counter() < deadline:
                time.sleep(0.0005)
    if up_at_end:
        t = time.perf_counter()
        ch.touch(UP, *points[-1])
        times.append(time.perf_counter() - t)
    return times


def line(x1, y1, x2, y2, n):
    """n points from (x1,y1) to (x2,y2) inclusive."""
    pts = []
    for i in range(n):
        f = i / max(1, n - 1)
        pts.append((round(x1 + (x2 - x1) * f, 1), round(y1 + (y2 - y1) * f, 1)))
    return pts


def drag(ch, x1, y1, x2, y2, duration=0.5, samples=None, hold_before=0.0, gap=None):
    """Sampled absolute-touch drag. Samples default: one per 5 ms of duration."""
    if samples is None:
        samples = max(2, int(duration / 0.005))
    if gap is None:
        gap = duration / max(1, samples)
    pts = line(x1, y1, x2, y2, samples)
    ch.touch(DOWN, *pts[0])
    if hold_before > 0:
        time.sleep(hold_before)
    times = []
    t_start = time.perf_counter()
    for p in pts[1:]:
        target = t_start + (gap * len(times))
        t = time.perf_counter()
        ch.touch(MOVE, *p)
        times.append(time.perf_counter() - t)
        remain = target + gap - time.perf_counter()
        if remain > 0:
            time.sleep(remain)
    ch.touch(UP, *pts[-1])
    return times
