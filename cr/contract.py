"""The shared observation/action contract used by live and simulated environments.

Coordinates are always in RoyaleSim tiles when they appear in ``Obs`` or ``Action``. The two conversion
helpers in this module are the only supported bridge to and from the 800x1340 device screen.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

SCREEN_W = 800.0
SCREEN_H = 1340.0
ARENA_W = 18
ARENA_H = 32
MAX_UNITS = 40
TICKS_PER_SECOND = 20

# Game/OCR spellings -> RoyaleSim catalogue spellings.
CARD_ALIASES = {
    "Archers": "Archer",
    "Mini P.E.K.K.A": "MiniPekka",
    "Mini Pekka": "MiniPekka",
    "P.E.K.K.A": "Pekka",
    "Mega Minion": "MegaMinion",
    "Goblin Barrel": "GoblinBarrel",
    "Skeleton Army": "SkeletonArmy",
    "Baby Dragon": "BabyDragon",
}


def canonical_card_name(name: str | None) -> str | None:
    """Return the simulator catalogue name for a game/OCR card name."""
    if not name:
        return None
    return CARD_ALIASES.get(name, name)


def screen_to_tile(px: float, py: float) -> tuple[float, float]:
    """Convert an 800x1340 screen point to sim tiles (low y is our side)."""
    return (px * ARENA_W / SCREEN_W, ARENA_H - py * ARENA_H / SCREEN_H)


def tile_to_screen(tx: float, ty: float) -> tuple[float, float]:
    """Convert sim tiles (low y is our side) to an 800x1340 screen point."""
    return (tx * SCREEN_W / ARENA_W, (ARENA_H - ty) * SCREEN_H / ARENA_H)


@dataclass(frozen=True)
class UnitObs:
    team: int
    card: str
    tx: float
    ty: float
    hp: float | None
    max_hp: float | None
    flying: bool | None
    level: int | None


@dataclass(frozen=True)
class Obs:
    tick: int
    overtime: bool
    my_elixir: float | None
    my_hand: tuple[str, ...]
    my_next: str | None
    my_tower_hp: tuple[float | None, float | None, float | None]
    foe_tower_hp: tuple[float | None, float | None, float | None]
    units: tuple[UnitObs, ...]
    foe_elixir: float | None
    foe_hand: tuple[str, ...] | None
    foe_deck_seen: tuple[str, ...]
    source: str
    quality: Mapping[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Action:
    slot: int
    tx: float
    ty: float

    @property
    def is_noop(self) -> bool:
        return self.slot < 0


NOOP = Action(slot=-1, tx=0.0, ty=0.0)
