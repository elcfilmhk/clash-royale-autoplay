"""CLI: python -m autoplay.runner --version v3 --matches 3 [--max-seconds 200]"""
import argparse
import json
import sys

from .runner import Runner


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v3", help="strategy version (v1/v2/v3 or full 3.0.0)")
    ap.add_argument("--matches", type=int, default=1, help="target consecutive wins")
    ap.add_argument("--max-seconds", type=int, default=200, help="per-match cap")
    ap.add_argument("--max-matches", type=int, default=5)
    ap.add_argument("--quiet", action="store_true")
    # Decision-panel guard: this bot plays RANKED matches, which Supercell's ToS forbids, and the
    # project is deliberately not runnable unattended. There is no cron/scheduled entry point; a human
    # has to pass this flag for every session.
    ap.add_argument("--attended", action="store_true",
                    help="required: confirm a human is present and supervising this session")
    a = ap.parse_args(argv)
    if not a.attended:
        print("refusing to play: pass --attended to confirm a supervised session.\n"
              "This project is research-only; automated ranked play breaks Supercell's Terms of Service,\n"
              "and there is intentionally no unattended/cron entry point.", file=sys.stderr)
        return 2

    r = Runner(version=a.version)
    print(f"strategy v{r.strategy.version} ({r.strategy.name})")
    res = r.run_series(n=a.matches, max_s=a.max_seconds, max_matches=a.max_matches)
    print("\nsummary:")
    for x in res:
        print(f"  {x['verdict']:<5} deploys={x['deploys']:<3} defends={x['defends']:<3} "
              f"gold ours={x['gold_bottom']} theirs={x['gold_top']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
