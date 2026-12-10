#!/usr/bin/env python3
"""Summarise a daily ladder block from its log — the machine-readable file the review cron reads.

The block runs 50 matches for ~2.5 h and writes one `.out` log. The review job needs counts, not a human
reading 2700 lines, so this turns the log into `~/.hermes/cra/daily/<date>.json`.

Two things this gets right that a naive regex does not:

* The result markers are `RESULT: win (...) deploys=N defends=N streak=N`. A pattern anchored on a bare
  `win deploys=` silently matches nothing and reports a 50-match block as `matches: 0`.
* A single day can hold several runs (`block on <sha>` headers): a crashed block, or a deliberate restart
  after a strategy commit. `--scope last` (default) reports the final block on its own build; every run is
  still listed under `runs` so an aborted attempt cannot be mistaken for a short day.
* A log with results but no `block on <sha>` header is one anonymous run, not zero matches. The sequential
  chain (`cra-blocks-3to5.sh`) tees each block straight from the runner, so its `.out` has no header and
  every one of its 106 matches read as `matches: 0` before this fallback. Trophies come from the runner's
  own `our trophies: N` line; the build is whatever `--build` says.

Usage:
    python tools/block_summary.py ~/.hermes/cra/daily/2026-12-09.out --out ~/.hermes/cra/daily/2026-12-09.json
    python tools/block_summary.py LOG --scope all --before 755 --after 780
"""
import argparse
import json
import math
import os
import re
import statistics
import sys

RUN_RE = re.compile(r"^\[\d\d:\d\d:\d\d\] block on (\S+) \| trophies before (\S+)")
VERSION_RE = re.compile(r"^\s*strategy (v[\d.]+)")
RESULT_RE = re.compile(
    r"RESULT:\s*(win|loss)\s*\((.*?)\)\s*deploys=(\d+)\s*defends=(\d+)\s*streak=(\d+)")
TROPHY_RE = re.compile(r"trophy ([+-]\d+)")
TROPHY_AFTER_RE = re.compile(r"trophies after (\S+)")
OUR_TROPHIES_RE = re.compile(r"our trophies: (\S+)")

STARVED = 15      # a win with fewer than this many deploys is a push we did not make
DUMPED = 40       # above this the elixir was thrown away


def wilson(w, n, z=1.96):
    """95% interval for a proportion — a bare 11/28 = 39% hides how wide it is."""
    if n == 0:
        return (0.0, 0.0)
    p = w / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - m) / d), min(1.0, (c + m) / d))


def parse_runs(text, build=None):
    """Split the log into runs, each with its pinned build, strategy version and results.

    A log with no `block on <sha>` header (the chain tees the runner directly) becomes one anonymous run
    rather than zero matches — the results are still in it.
    """
    runs = []
    headerless = []
    for line in text.splitlines():
        m = RUN_RE.search(line)
        if m:
            runs.append({"build": m.group(1), "trophies_before": m.group(2), "version": None, "rows": []})
            continue
        r = RESULT_RE.search(line)
        if not runs:
            if r:
                t = TROPHY_RE.search(r.group(2))
                headerless.append({
                    "verdict": r.group(1),
                    "delta": int(t.group(1)) if t else None,
                    "deploys": int(r.group(3)),
                    "defends": int(r.group(4)),
                    "streak": int(r.group(5)),
                })
            continue
        if runs[-1]["version"] is None:
            v = VERSION_RE.search(line)
            if v:
                runs[-1]["version"] = v.group(1)
        if r:
            t = TROPHY_RE.search(r.group(2))
            runs[-1]["rows"].append({
                "verdict": r.group(1),
                "delta": int(t.group(1)) if t else None,
                "deploys": int(r.group(3)),
                "defends": int(r.group(4)),
                "streak": int(r.group(5)),
            })
    if not runs and headerless:
        ours = OUR_TROPHIES_RE.search(text)
        v = VERSION_RE.search(text)
        runs.append({"build": build or "unknown",
                     "trophies_before": ours.group(1) if ours else None,
                     "version": v.group(1) if v else None,
                     "rows": headerless})
    return runs


def summarise(rows, before=None, after=None):
    n = len(rows)
    w = sum(1 for r in rows if r["verdict"] == "win")
    seq = "".join("W" if r["verdict"] == "win" else "L" for r in rows)
    best = cur = 0
    for ch in seq:
        cur = cur + 1 if ch == "W" else 0
        best = max(best, cur)
    lo, hi = wilson(w, n)
    deploys = [r["deploys"] for r in rows]
    defends = [r["defends"] for r in rows]
    known = [r["delta"] for r in rows if r["delta"] is not None]
    return {
        "matches": n,
        "wins": w,
        "losses": n - w,
        "win_rate": round(100.0 * w / n, 1) if n else None,
        "win_rate_ci95": [round(100 * lo, 1), round(100 * hi, 1)] if n else None,
        "longest_win_streak": best,
        "deploys_mean": round(statistics.mean(deploys), 1) if deploys else None,
        "defends_mean": round(statistics.mean(defends), 1) if defends else None,
        # STARVATION IS A RATE, NOT A COUNT. For days this counted matches with <15 deploys and called them
        # starved; every such match turned out to be a SHORT match (81-113 s), and deploys per minute never fell
        # below 6.5 in 43 matches. A 10-deploy match lasting 90 s is a normal density; a 20-deploy match lasting
        # 170 s is the thin one. Keep the raw count for continuity but report the rate that actually means
        # something.
        "deploys_per_min_mean": round(statistics.mean([r["deploys_per_min"] for r in rows]), 1)
        if rows and all(r.get("deploys_per_min") is not None for r in rows) else None,
        "starved": sum(1 for r in rows if (r.get("deploys_per_min") or 99) < 5.0),
        "starved_by_count_legacy": sum(1 for d in deploys if d < STARVED),
        "dumped": sum(1 for d in deploys if d > DUMPED),
        "trophy_delta_known": sum(known),
        "trophy_delta_unread": n - len(known),
        "trophies_before": before,
        "trophies_after": after,
        "seq": seq,
    }


def build_summary(text, date, scope="last", before=None, after=None, build=None):
    runs = parse_runs(text, build)
    if scope == "last":
        chosen = runs[-1:] if runs else []
    else:
        chosen = runs
    rows = [row for r in chosen for row in r["rows"]]
    if before is None and chosen:
        before = chosen[-1]["trophies_before"]
    if after is None:
        m = TROPHY_AFTER_RE.search(text)
        if m:
            after = m.group(1)
    out = {"date": date, "scope": scope,
           "build": chosen[-1]["build"] if chosen else None,
           "strategy": chosen[-1]["version"] if chosen else None}
    out.update(summarise(rows, before, after))
    out["runs"] = [{"build": r["build"], "strategy": r["version"],
                    "trophies_before": r["trophies_before"],
                    "matches": len(r["rows"]),
                    "wins": sum(1 for x in r["rows"] if x["verdict"] == "win")} for r in runs]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("log")
    ap.add_argument("--date", default=None, help="YYYY-MM-DD; defaults to the log filename stem")
    ap.add_argument("--out", default=None, help="write JSON here (default: stdout)")
    ap.add_argument("--scope", choices=["last", "all"], default="last")
    ap.add_argument("--before", default=None)
    ap.add_argument("--after", default=None)
    ap.add_argument("--build", default=None,
                    help="build SHA for a header-less log (the chain tees the runner directly)")
    ap.add_argument("--min-matches", type=int, default=3,
                    help="exit 2 below this — a block that recorded <3 results did not run")
    a = ap.parse_args(argv)

    text = open(a.log, errors="replace").read()
    stem = os.path.basename(a.log)
    date = a.date or (stem[:-4] if stem.endswith(".out") else stem)
    summary = build_summary(text, date, a.scope, a.before, a.after, a.build)

    blob = json.dumps(summary, ensure_ascii=False, indent=2)
    if a.out:
        with open(a.out, "w") as f:
            f.write(blob + "\n")
    else:
        print(blob)
    print(f"{summary['matches']} matches, {summary['wins']}W-{summary['losses']}L, "
          f"streak {summary['longest_win_streak']}, trophies {summary['trophies_before']}->"
          f"{summary['trophies_after']}, runs {len(summary['runs'])}", file=sys.stderr)
    if summary["matches"] < a.min_matches:
        print(f"BLOCK INCOMPLETE: {summary['matches']} results (< {a.min_matches})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
