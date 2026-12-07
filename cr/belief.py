"""Public-information opponent belief state.

The first implementation models elixir from observed plays plus regeneration. It deliberately does not invent
the opponent's opening hand: the produced hand remains unknown until a cycle model can account for every observed
card. A small recent-play memory is exposed as a constraint for later sampling.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field, replace
from typing import Iterable

from cr.contract import Obs, canonical_card_name

TICKS_PER_SECOND = 20.0
ELIXIR_REGEN_SECONDS = 2.8
ELIXIR_PER_TICK = 1.0 / (ELIXIR_REGEN_SECONDS * TICKS_PER_SECOND)


@dataclass
class OpponentBelief:
    deck: tuple[str, ...]
    elixir: float = 5.0
    last_tick: int = 0
    elixir_multiplier: float = 1.0
    seen_cards: set[str] = field(default_factory=set)
    recent_plays: deque[str] = field(default_factory=lambda: deque(maxlen=8))

    @property
    def blocked_cards(self) -> tuple[str, ...]:
        """Cards that cannot be in hand immediately after the last four plays."""
        return tuple(self.recent_plays)[-4:]

    @property
    def possible_hand_pool(self) -> tuple[str, ...]:
        blocked = set(self.blocked_cards)
        return tuple(card for card in self.deck if card not in blocked)

    def reset(self) -> None:
        self.elixir = 5.0
        self.last_tick = 0
        self.elixir_multiplier = 1.0
        self.seen_cards.clear()
        self.recent_plays.clear()

    def advance(self, tick: int, multiplier: float | None = None) -> None:
        tick = int(tick)
        if multiplier is not None:
            self.elixir_multiplier = max(1.0, float(multiplier))
        if tick < self.last_tick:
            self.reset()
        dt = max(0, tick - self.last_tick)
        cap = 10.0 * self.elixir_multiplier
        self.elixir = min(cap, self.elixir + dt * ELIXIR_PER_TICK * self.elixir_multiplier)
        self.last_tick = tick

    def observe_play(
        self,
        tick: int,
        card: str,
        cost: float,
        *,
        multiplier: float | None = None,
    ) -> None:
        self.advance(tick, multiplier)
        name = canonical_card_name(card)
        if name:
            self.seen_cards.add(name)
            self.recent_plays.append(name)
        self.elixir = max(0.0, self.elixir - float(cost))

    def observe_plays(
        self,
        tick: int,
        plays: Iterable[tuple[str, float]],
        *,
        multiplier: float | None = None,
    ) -> None:
        for card, cost in plays:
            self.observe_play(tick, card, cost, multiplier=multiplier)

    def apply(self, obs: Obs, *, quality: float = 0.6) -> Obs:
        """Fill only the opponent fields with estimated values."""
        q = dict(obs.quality)
        q["foe_elixir"] = float(quality)
        return replace(
            obs,
            foe_elixir=float(self.elixir),
            foe_deck_seen=tuple(sorted(self.seen_cards | set(obs.foe_deck_seen))),
            quality=q,
        )
