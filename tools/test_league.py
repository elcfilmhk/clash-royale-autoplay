"""Acceptance checks for the offline league and ELO layer."""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for path in (ROOT, os.path.join(ROOT, "simlab")):
    if path not in sys.path:
        sys.path.insert(0, path)

from cr.league import EloTable, expected_score, paired_eval, promotion_gate  # noqa: E402
from cr.league.runner import smoke_league  # noqa: E402

FAILED: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILED.append(name)


def test_elo_math() -> None:
    check("equal ratings expect 0.5", abs(expected_score(1000, 1000) - 0.5) < 1e-12)
    check("higher rating is favoured", expected_score(1200, 1000) > 0.75)
    table = EloTable()
    table.add("a")
    table.add("b")
    table.update("a", "b", 1.0)
    check("winner gains and loser loses equally",
          table.ratings["a"] > 1000 and table.ratings["b"] < 1000
          and abs((table.ratings["a"] - 1000) + (table.ratings["b"] - 1000)) < 1e-12)


def test_promotion_gate() -> None:
    strong = promotion_gate(90, 10, 0, 0.75, min_games=100)
    weak = promotion_gate(70, 10, 20, 0.75, min_games=100)
    small = promotion_gate(17, 1, 2, 0.40, min_games=100)
    check("strong interval clears the incumbent", strong["promoted"], str(strong))
    check("overlapping interval is rejected", not weak["promoted"], str(weak))
    check("small-N runs cannot promote", not small["promoted"], str(small))


def test_paired_summary() -> None:
    from cr.league import cycle_control, noop

    result = paired_eval(cycle_control(), noop(), n=6, seed0=73000, delay=30)
    check("paired evaluation accounts for every game",
          result.n == 6 and result.wins + result.draws + result.losses == 6,
          f"{result.wins}/{result.draws}/{result.losses}")
    check("cycle policy beats no-op", result.wins > result.losses,
          f"{result.wins}-{result.losses}")


def test_weakened_policy_ranks_below_parent() -> None:
    league = smoke_league(n_per_pair=12)
    ranking = league.ranking()
    ranks = {name: i for i, (name, _) in enumerate(ranking)}
    ratings = dict(ranking)
    check("no-op is ranked below cycle", ranks["noop"] > ranks["cycle"],
          f"{ranking}")
    check("ELO separates the negative control", ratings["cycle"] > ratings["noop"],
          f"cycle={ratings['cycle']:.1f} noop={ratings['noop']:.1f}")


TEST_FUNCTIONS = [test_elo_math, test_promotion_gate, test_paired_summary, test_weakened_policy_ranks_below_parent]


def run_all() -> int:
    FAILED.clear()
    for test in TEST_FUNCTIONS:
        test()
    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed: {', '.join(FAILED)}")
        return 1
    print("all league checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_all())
