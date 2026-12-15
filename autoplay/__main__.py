"""CLI: python -m autoplay --version 9.4 --matches 8 [--max-seconds 200]"""
import argparse
import os
import sys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v3", help="strategy version (v1/v2/v3 or full 3.0.0)")
    ap.add_argument("--deck", default=None,
                    help="deck combo from data/decks.json (the in-game deck must match it)")
    ap.add_argument("--matches", type=int, default=1, help="target consecutive wins")
    ap.add_argument("--max-seconds", type=int, default=200, help="per-match cap")
    ap.add_argument("--max-matches", type=int, default=5)
    ap.add_argument("--mode", default=os.environ.get("CRA_MODE", "ladder"),
                    choices=["ladder", "campaign"],
                    help="ladder (crowns) or campaign (Chaos Trials, gold objective)")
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

    if a.deck:
        os.environ["CRA_DECK"] = a.deck
    # Runner imports cards at module import time. Import it only after --deck sets CRA_DECK, or the process
    # builds its card positions and printed deck name from the default selector.
    from .runner import Runner
    r = Runner(version=a.version, mode=a.mode)
    print(f"strategy v{r.strategy.version} ({r.strategy.name})  mode={r.mode}")
    try:
        from .cards import DECK_NAME, DECK
        print(f"deck {DECK_NAME}: " + " · ".join(c[0] for c in DECK))
    except Exception:
        pass
    if r.mode == "campaign":
        res = r.run_campaign(max_matches=a.max_matches, max_s=a.max_seconds)
    else:
        res = r.run_series(n=a.matches, max_s=a.max_seconds, max_matches=a.max_matches)
    print("\nsummary:")
    for x in res:
        gout = x.get('gold_bottom', x.get('gold_ours'))
        gthe = x.get('gold_top', x.get('gold_theirs'))
        print(f"  {x['verdict']:<5} deploys={x.get('deploys', 0):<3} defends={x.get('defends', 0):<3} "
              f"gold ours={gout} theirs={gthe}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
