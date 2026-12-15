"""Win rate per deck, straight from the run logs - no reader involved.

Every match writes `RESULT: win|loss` and each block writes its `deck <name>:` line, so the tally is independent of the
hand reader that has been in question.

    python tools/deck_record.py
"""
import glob
import os
import re
from collections import defaultdict

LOGS = os.path.expanduser("~/.hermes/cra/daily")

deck_re = re.compile(r"^deck ([a-z0-9-]+):")
res_re = re.compile(r"RESULT: (win|loss)")


def main():
    rec = defaultdict(lambda: {"win": 0, "loss": 0, "blocks": 0})
    for path in sorted(glob.glob(os.path.join(LOGS, "*.out")) + glob.glob(os.path.join(LOGS, "archive", "*.out"))):
        deck = None
        seen_block = set()
        for line in open(path, errors="ignore"):
            m = deck_re.match(line)
            if m:
                deck = m.group(1)
                if deck not in seen_block:
                    rec[deck]["blocks"] += 1
                    seen_block.add(deck)
                continue
            if deck is None:
                continue
            r = res_re.search(line)
            if r:
                rec[deck][r.group(1)] += 1

    print(f"{'deck':22s} {'W':>4s} {'L':>4s} {'n':>4s} {'win%':>6s} {'blocks':>6s}")
    for deck, v in sorted(rec.items(), key=lambda kv: -(kv[1]["win"] + kv[1]["loss"])):
        n = v["win"] + v["loss"]
        if not n:
            continue
        print(f"{deck:22s} {v['win']:4d} {v['loss']:4d} {n:4d} {100 * v['win'] / n:6.1f} {v['blocks']:6d}")


if __name__ == "__main__":
    main()
