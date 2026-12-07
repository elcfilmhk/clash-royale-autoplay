"""Paired, side-swapped match evaluation and a small round-robin ELO league."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from itertools import combinations

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SIMLAB = os.path.join(ROOT, "simlab")
for path in (ROOT, SIMLAB):
    if path not in sys.path:
        sys.path.insert(0, path)

import runner as R  # noqa: E402

from cr.league.elo import EloTable, wilson_interval  # noqa: E402
from cr.league.opponents import OpponentSpec, cycle_control, noop  # noqa: E402


@dataclass(frozen=True)
class MatchSummary:
    candidate: str
    opponent: str
    n: int
    wins: int
    draws: int
    losses: int
    tower_dealt: float
    tower_lost: float

    @property
    def win_rate(self) -> float:
        return self.wins / self.n if self.n else 0.0

    @property
    def interval(self) -> tuple[float, float]:
        return wilson_interval(self.wins, self.n)


def paired_eval(
    candidate: OpponentSpec,
    opponent: OpponentSpec,
    *,
    n: int = 40,
    seed0: int = 91000,
    delay: int = 30,
) -> MatchSummary:
    """Play the same seeds with the candidate on both sides of the board."""
    if n < 0 or n % 2:
        raise ValueError("paired evaluation requires a non-negative even number of games")
    wins = draws = losses = 0
    dealt = lost = 0.0
    for i in range(n):
        swap = i % 2 == 1
        cand_policy = candidate.make()
        opp_policy = opponent.make()
        if swap:
            a, b = opp_policy, cand_policy
            deck_a, deck_b = list(opponent.deck), list(candidate.deck)
            mine = 1
        else:
            a, b = cand_policy, opp_policy
            deck_a, deck_b = list(candidate.deck), list(opponent.deck)
            mine = 0
        match = R.play_match(
            a,
            b,
            seed=seed0 + i // 2,
            deck_a=deck_a,
            deck_b=deck_b,
            command_delay_ticks=delay,
        )
        winner = match["winner"]
        if winner == mine:
            wins += 1
        elif winner in (-1, None):
            draws += 1
        else:
            losses += 1
        dealt += sum(match["tower_dealt"]) if mine == 0 else sum(match["tower_lost"])
        lost += sum(match["tower_lost"]) if mine == 0 else sum(match["tower_dealt"])
    return MatchSummary(
        candidate=candidate.name,
        opponent=opponent.name,
        n=n,
        wins=wins,
        draws=draws,
        losses=losses,
        tower_dealt=dealt / n if n else 0.0,
        tower_lost=lost / n if n else 0.0,
    )


@dataclass
class League:
    opponents: list[OpponentSpec]
    delay: int = 30
    seed0: int = 91000

    def __post_init__(self) -> None:
        names = [o.name for o in self.opponents]
        if len(set(names)) != len(names):
            raise ValueError("opponent names must be unique")
        self.table = EloTable()
        for opponent in self.opponents:
            self.table.add(opponent.name)
        self.results: list[MatchSummary] = []

    def run(self, n_per_pair: int = 40) -> "League":
        self.table = EloTable()
        for opponent in self.opponents:
            self.table.add(opponent.name)
        self.results.clear()
        for left, right in combinations(self.opponents, 2):
            result = paired_eval(left, right, n=n_per_pair, seed0=self.seed0, delay=self.delay)
            self.results.append(result)
            score = (result.wins + 0.5 * result.draws) / result.n
            self.table.update(left.name, right.name, score, games=result.n)
        return self

    def ranking(self) -> list[tuple[str, float]]:
        return self.table.ranking()

    def result(self, candidate: str, opponent: str) -> MatchSummary:
        for result in self.results:
            if result.candidate == candidate and result.opponent == opponent:
                return result
        raise KeyError((candidate, opponent))


def smoke_league(n_per_pair: int = 20) -> League:
    """A small ranking check: the no-op arm must finish below a real cycle policy."""
    return League([cycle_control(), noop()], delay=30).run(n_per_pair)
