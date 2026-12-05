"""Opponent model: what has he played, how much elixir is he down, and what archetype is he?

Why: Jerry's recordings show the opponent's archetype decides which tech is correct. A swarm deck (his replay:
136 skeletons, 132 goblins, 80 minions, densest cluster 15 units in 120 px) is beaten by Fireball/Arrows on the
cluster and loses to a supported tank; a beatdown deck is beaten by trading efficiently and counterpushing. One
fixed policy cannot be right for both, so the engine needs a live read of what he is doing.

Method: every enemy unit the ONNX detector first sights becomes one observation (tracks already deduplicate
across frames - a unit is counted once, when its track is created). Summing the known elixir cost of those cards
gives a floor on what he has spent, i.e. an estimate of how much elixir he does NOT have right now.

This is deliberately a floor, not a point estimate: units we never saw (killed between frames, spells) are
invisible, so the number under-reports. It is still enough to answer "is he sitting on elixir or has he spent it".

Costs are the game's standard values; unknown units are ignored rather than guessed.
"""
from collections import Counter

COST = {
    "skeleton": 1, "goblin": 2, "spear_goblin": 2, "bomber": 3, "brawler": 3,
    "minion": 3, "archer": 3, "knight": 3, "archers": 3, "goblins": 3,
    "minipekka": 4, "mini_p.e.k.k.a": 4, "musketeer": 4, "valkyrie": 4,
    "hungry_dragon": 4, "goblin_cage": 4, "fireball": 4, "hog_rider": 4,
    "giant": 5, "prince": 5, "wizard": 5, "witch": 5, "balloon": 5,
    "pekka": 7, "golem": 8, "royal_giant": 6,
}

TANKS = {"giant", "prince", "valkyrie", "minipekka", "pekka", "golem", "royal_giant", "balloon"}
CHEAP = {n for n, c in COST.items() if c <= 3}


class OpponentModel:
    def __init__(self):
        self.seen = Counter()          # card -> how many units of it were first sighted
        self.unknown = Counter()

    def observe(self, new_units):
        """new_units: enemy unit dicts seen for the first time this frame (track just created)."""
        for u in new_units or []:
            n = (u.get("name") or "").lower().replace(" ", "_")
            if not n:
                continue
            if n in COST:
                self.seen[n] += 1
            else:
                self.unknown[n] += 1

    @property
    def elixir_spent(self) -> int:
        return sum(COST.get(n, 0) * c for n, c in self.seen.items())

    @property
    def total_units(self) -> int:
        return sum(self.seen.values())

    def archetype(self) -> str:
        """Cheap heuristic, reported in the log so it can be checked against the replay."""
        if self.total_units < 4:
            return "unknown"
        cheap = sum(c for n, c in self.seen.items() if n in CHEAP)
        tanks = sum(c for n, c in self.seen.items() if n in TANKS)
        if cheap >= 0.65 * self.total_units or self.total_units >= 18 and cheap > tanks:
            return "swarm"
        if tanks >= 3:
            return "beatdown"
        return "cycle"

    def elixir_now(self, elapsed: float, mult: float = 1.0) -> float:
        """UPPER BOUND on the elixir he holds right now.

        He regenerates one point per 2.8 s (faster at 2x/3x), capped at 10 per point of the multiplier.
        What he spent is a FLOOR (we only see units that reached a frame), so subtracting it OVER-estimates
        what is left. That is the safe direction for a rush: we only claim "he is out" when even the
        optimistic bound is low, so a rush is never launched on an unproven read.
        """
        if elapsed <= 0:
            return 10.0 * mult
        regen = (elapsed / 2.8) * max(1.0, mult)
        return max(0.0, min(10.0 * max(1.0, mult), regen) - self.elixir_spent)

    def summary(self) -> dict:
        return {"archetype": self.archetype(), "units": self.total_units,
                "elixir_floor": self.elixir_spent,
                "cards": dict(self.seen.most_common(6))}

    def summary_at(self, elapsed: float, mult: float = 1.0) -> dict:
        d = self.summary()
        d["elixir_max"] = round(self.elixir_now(elapsed, mult), 1)
        return d

    def line(self) -> str:
        s = self.summary()
        cards = " ".join(f"{k}x{v}" for k, v in s["cards"].items())
        return (f"opp: {s['archetype']} | units={s['units']} elixir>={s['elixir_floor']} | {cards}")
