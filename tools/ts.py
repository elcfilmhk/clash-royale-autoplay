"""Prefix every line of stdin with a wall-clock timestamp, so a match log becomes a timeline.

    CRA_PROBE=1 CRA_DUMP=1 python -u -m autoplay ... 2>&1 | python -u tools/ts.py | tee runs/m1.log

Without this the log records the strategy's own match clock (t=12.3s) but not when the tap actually went out, so
"how long between deciding and touching the screen" - the thing that decides whether a defence lands in time -
cannot be measured. Line-buffered because the runner prints progressively.
"""
import sys
import time


def main():
    for line in sys.stdin:
        sys.stdout.write(f"{time.time():.3f} {line}")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
