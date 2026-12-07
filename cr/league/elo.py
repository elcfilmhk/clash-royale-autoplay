"""ELO updates, Wilson intervals, and the promotion rule for offline policy comparisons."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

DEFAULT_RATING = 1000.0
DEFAULT_K = 24.0


def expected_score(rating_a: float, rating_b: float) -> float:
    return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0))


@dataclass
class EloTable:
    ratings: dict[str, float] = field(default_factory=dict)
    k: float = DEFAULT_K

    def add(self, name: str, rating: float = DEFAULT_RATING) -> None:
        self.ratings.setdefault(name, float(rating))

    def update(self, name_a: str, name_b: str, score_a: float, games: int = 1) -> tuple[float, float]:
        """Update a pair after one game, or an aggregate score over ``games`` games."""
        self.add(name_a)
        self.add(name_b)
        expected = expected_score(self.ratings[name_a], self.ratings[name_b])
        delta = self.k * int(games) * (float(score_a) - expected)
        self.ratings[name_a] += delta
        self.ratings[name_b] -= delta
        return self.ratings[name_a], self.ratings[name_b]

    def ranking(self) -> list[tuple[str, float]]:
        return sorted(self.ratings.items(), key=lambda item: (-item[1], item[0]))


def wilson_interval(wins: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = wins / n
    denom = 1.0 + z * z / n
    centre = p + z * z / (2.0 * n)
    radius = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n))
    return ((centre - radius) / denom, (centre + radius) / denom)


def promotion_gate(
    candidate_wins: int,
    candidate_draws: int,
    candidate_losses: int,
    incumbent_rate: float,
    *,
    min_games: int = 100,
) -> dict:
    """Apply the project rule: the candidate's 95% interval must clear the incumbent point estimate."""
    n = candidate_wins + candidate_draws + candidate_losses
    lo, hi = wilson_interval(candidate_wins, n)
    enough_games = n >= min_games
    promoted = enough_games and lo > float(incumbent_rate)
    return {
        "n": n,
        "wins": candidate_wins,
        "draws": candidate_draws,
        "losses": candidate_losses,
        "win_rate": candidate_wins / n if n else 0.0,
        "ci_lo": lo,
        "ci_hi": hi,
        "incumbent_rate": float(incumbent_rate),
        "enough_games": enough_games,
        "promoted": promoted,
    }
