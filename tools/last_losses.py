"""Pull the last N lost matches out of the run logs as compact one-block summaries, for review by a local model.

Each block carries only what the log actually records per match: strategy version, deploy/defend counts, how the
deploys were confirmed, elixir efficiency, duration, trophy delta and the dominant decision types.

    python tools/last_losses.py --n 15 > /tmp/last_losses.txt
"""
import argparse
import glob
import os
import re
from collections import Counter

LOGS = os.path.expanduser("~/.hermes/cra/daily")

match_re = re.compile(r"^=== match (\d+) \(strategy (v[\d.]+)\) ===")
res_re = re.compile(r"RESULT: (win|loss)\s+\(banner_y=(\d+), trophy ([^)]+)\)\s+deploys=(\d+) defends=(\d+)"
                    r"(?:\s+attempts=(\d+))?")
decision_re = re.compile(r"^t=\s*[\d.]+s (\w[\w-]*)")
deploys_re = re.compile(r"deploys: confirmed hand=(\d+) elixir=(\d+) \| retried=(\d+) gaveup=(\d+)")
elixir_re = re.compile(r"elixir: generated (\d+), spent (\d+)")
dur_re = re.compile(r"match over after (\d+)s")


def blocks():
    files = sorted(glob.glob(os.path.join(LOGS, "*.out")) +
                   glob.glob(os.path.join(LOGS, "archive", "*.out")),
                   key=os.path.getmtime)
    out = []
    for path in files:
        cur = None
        for line in open(path, errors="ignore"):
            m = match_re.match(line.strip())
            if m:
                cur = {"strategy": m.group(2), "decisions": Counter(), "lines": []}
                continue
            if cur is None:
                continue
            d = decision_re.match(line)
            if d:
                cur["decisions"][d.group(1)] += 1
            dm = deploys_re.search(line)
            if dm:
                cur["hand"] = int(dm.group(1))
                cur["elixir_confirm"] = int(dm.group(2))
                cur["retried"] = int(dm.group(3))
                cur["gaveup"] = int(dm.group(4))
            em = elixir_re.search(line)
            if em:
                cur["gen"] = int(em.group(1))
                cur["spent"] = int(em.group(2))
            tm = dur_re.search(line)
            if tm:
                cur["dur"] = int(tm.group(1))
            r = res_re.search(line)
            if r:
                cur["result"] = r.group(1)
                cur["banner_y"] = int(r.group(2))
                cur["trophy"] = r.group(3).strip()
                cur["deploys"] = int(r.group(4))
                cur["defends"] = int(r.group(5))
                cur["attempts"] = int(r.group(6)) if r.group(6) else None
                cur["file"] = os.path.basename(path)
                out.append(cur)
                cur = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=15)
    a = ap.parse_args()

    bs = [b for b in blocks() if b.get("result") == "loss"]
    print(f"# last {a.n} losses (of {len(bs)} losses on record)\n")
    for b in bs[-a.n:]:
        top = ", ".join(f"{k}={v}" for k, v in b["decisions"].most_common(5))
        print(f"strategy {b['strategy']} | dur {b.get('dur')}s | deploys {b['deploys']} (confirmed hand {b.get('hand')} "
              f"/ elixir {b.get('elixir_confirm')}, gaveup {b.get('gaveup')}, retried {b.get('retried')}) "
              f"| defends {b['defends']} | attempts {b.get('attempts')} | trophy {b['trophy']} "
              f"| elixir gen {b.get('gen')} spent {b.get('spent')}")
        print(f"    decisions: {top}")


if __name__ == "__main__":
    main()
