"""Build a move-by-move timeline for one match: intent -> tap -> observed effect -> opponent response.

Needs a log written with wall-clock timestamps on every line. The runner's output is piped through
tools/ts.py when recording a match:

    CRA_PROBE=1 CRA_DUMP=1 python -u -m autoplay ... | python -u tools/ts.py | tee runs/m1.log

Columns per move: when the strategy decided, when the card tap actually went out, how long verification took,
what the deploy did (hand advanced / elixir fell / retried / gave up / no verdict), where the unit landed versus
where it was aimed, and what the elixir reading claimed at decision time.

    python tools/match_timeline.py runs/m1.log            # table + summary
    python tools/match_timeline.py runs/m1.log --csv      # write runs/timeline-<log>.csv
"""
import argparse
import csv
import os
import re
import statistics
import sys

PAT_TS = re.compile(r"^(\d{10,}\.\d{3})\s+(.*)$")
PAT_DECIDE = re.compile(r"t=\s*([\d.]+)s\s+(.+?)\s*->\s*(\S+) \((\d+)\) @\((\d+), (\d+)\) elixir_before=([\d.]+)")
PAT_SELECT = re.compile(r"\[select\] slot (\d+) x=(\d+) selection_changed=(\w+)")
PAT_TAP = re.compile(r"\[deploy\] (\S+?) slot (\d+) via (\w+) @x=(-?\d+)")
PAT_PLAYED = re.compile(r"\[deploy\] (\S+?) slot (\d+): played \(hand advanced\)")
PAT_ELIXIR = re.compile(r"\[deploy\] (\S+?) slot (\d+): hand looks unchanged but elixir fell ([\d.]+) of (\d+)")
PAT_RETRY = re.compile(r"\[deploy\] (\S+?) slot (\d+): no spend - retry at x=(-?\d+)")
PAT_GIVEUP = re.compile(r"\[deploy\] (\S+?) slot (\d+): still in hand after retry")
PAT_NOVERDICT = re.compile(r"\[deploy\] (\S+?) slot (\d+): unreadable")
PAT_PLACE = re.compile(r"\[place\] (\S+).*?aim=\((\d+),\s*(\d+)\).*?err=\s*([\d.]+)px")
PAT_PLACE_LAND = re.compile(r"land=\((\d+),(\d+)\)")
PAT_CLOCK = re.compile(r"\[clock\] t=([\d.]+)s elixir_rate=(\d+)x elixir=(\S+) conf=([\d.]+)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--csv", action="store_true")
    a = ap.parse_args()
    lines = []
    for raw in open(a.log, encoding="utf-8", errors="replace"):
        m = PAT_TS.match(raw.rstrip("\n"))
        if m:
            lines.append((float(m.group(1)), m.group(2)))
    if not lines:
        print("no timestamps in this log - rerun the match through tools/ts.py")
        return 1

    moves = []          # one per deploy, built from the tap line outwards
    cur = None
    clocks = []
    # Line order in a real log is: [select] -> [deploy] ... via tap -> t=... ->role card @(aim) -> played/place.
    # So the tap starts a move and the decision line that follows it belongs to that same move.
    last_sel = None
    for ts, txt in lines:
        if PAT_SELECT.search(txt):
            last_sel = ts
            continue
        m_tap = PAT_TAP.search(txt)
        if m_tap:
            cur = {"card": m_tap.group(1), "slot": int(m_tap.group(2)), "t_tap": ts,
                   "tap_x": int(m_tap.group(4))}
            if last_sel is not None:
                cur["t_select"] = last_sel
            moves.append(cur)
            continue
        if cur is None:
            continue
        m = PAT_DECIDE.search(txt)
        if m and "t" not in cur:
            cur["t"] = float(m.group(1))
            cur["role"] = m.group(2).split()[0]
            cur["cost"] = int(m.group(4))
            cur["aim"] = (int(m.group(5)), int(m.group(6)))
            cur["elixir"] = float(m.group(7))
            continue
        m = PAT_PLAYED.search(txt)
        if m:
            cur.setdefault("verdict", "hand")
            cur.setdefault("t_verified", ts)
            continue
        m = PAT_ELIXIR.search(txt)
        if m:
            cur.setdefault("verdict", "elixir")
            cur["drop"] = float(m.group(3))
            cur.setdefault("t_verified", ts)
            continue
        m = PAT_RETRY.search(txt)
        if m:
            cur["retried"] = int(m.group(3))
            continue
        if PAT_GIVEUP.search(txt):
            cur.setdefault("verdict", "gaveup")
            cur.setdefault("t_verified", ts)
            continue
        if PAT_NOVERDICT.search(txt):
            cur.setdefault("verdict", "no-verdict")
            cur.setdefault("t_verified", ts)
            continue
        m = PAT_PLACE.search(txt)
        if m:
            cur["err_px"] = float(m.group(4))
            lm = PAT_PLACE_LAND.search(txt)
            if lm:
                cur["land"] = (int(lm.group(1)), int(lm.group(2)))
            continue
        m = PAT_CLOCK.search(txt)
        if m:
            clocks.append((float(m.group(1)), m.group(3), float(m.group(4))))

    moves = [m for m in moves if "t" in m and "aim" in m]

    print(f"{'t':>6} {'role':<8} {'card':<14} {'cost':>4} {'elix':>5} {'sel_ms':>6} {'tap_ms':>6} {'ver_ms':>6} "
          f"{'result':<10} {'err_px':>6}")
    lats_sel, lats_tap, lats_ver = [], [], []
    for m in moves:
        sel = (m["t_tap"] - m["t_select"]) * 1000 if ("t_select" in m and "t_tap" in m) else None
        tap = None
        ver = (m["t_verified"] - m["t_tap"]) * 1000 if ("t_verified" in m and "t_tap" in m) else None
        for v, store in ((sel, lats_sel), (tap, lats_tap), (ver, lats_ver)):
            if v is not None:
                store.append(v)
        err_s = f"{m['err_px']:.0f}" if "err_px" in m else ""
        print(f"{m['t']:6.1f} {m['role']:<8} {m['card']:<14} {m['cost']:>4} {m['elixir']:>5.2f} "
              f"{'' if sel is None else f'{sel:.0f}':>6} {'' if tap is None else f'{tap:.0f}':>6} "
              f"{'' if ver is None else f'{ver:.0f}':>6} {m.get('verdict','?'):<10} {err_s:>6}")

    n = len(moves)
    played = sum(1 for m in moves if m.get("verdict") in ("hand", "elixir"))
    gave = sum(1 for m in moves if m.get("verdict") == "gaveup")
    retr = sum(1 for m in moves if "retried" in m)
    errs = [m["err_px"] for m in moves if "err_px" in m]
    print(f"\n  moves {n}: {played} confirmed, {retr} retried, {gave} gave up, "
          f"{sum(1 for m in moves if m.get('verdict') == 'no-verdict')} no verdict")
    for name, arr in (("select->place tap", lats_sel), ("tap->verified", lats_ver)):
        if arr:
            print(f"  {name:<18} median {statistics.median(arr):5.0f} ms   p90 {sorted(arr)[int(.9*len(arr))-1]:5.0f} ms")
    if errs:
        print(f"  placement error    median {statistics.median(errs):5.0f} px  "
              f"p90 {sorted(errs)[int(.9*len(errs))-1]:5.0f} px  (includes walk-off)")
    if clocks:
        head = [c[2] for c in clocks[: max(1, len(clocks)//3)]]
        tail = [c[2] for c in clocks[-max(1, len(clocks)//3):]]
        print(f"  elixir-read conf   first third {statistics.mean(head):.2f} -> last third {statistics.mean(tail):.2f}")
        unread = sum(1 for c in clocks if c[1] == "None")
        print(f"  elixir unreadable  {unread}/{len(clocks)} samples ({100*unread/len(clocks):.0f}%)")

    if a.csv:
        out = "runs/timeline-" + os.path.basename(a.log).replace(".log", "") + ".csv"
        with open(out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["t", "role", "card", "cost", "elixir_read", "t_select", "t_tap", "t_verified",
                        "result", "retry_x", "aim_x", "aim_y", "land_x", "land_y", "err_px"])
            for m in moves:
                w.writerow([m["t"], m["role"], m["card"], m["cost"], m["elixir"],
                            m.get("t_select", ""), m.get("t_tap", ""), m.get("t_verified", ""),
                            m.get("verdict", ""), m.get("retried", ""),
                            m["aim"][0], m["aim"][1],
                            m.get("land", ("", ""))[0], m.get("land", ("", ""))[1], m.get("err_px", "")])
        print(f"  csv: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
