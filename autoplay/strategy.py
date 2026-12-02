"""Versioned Clash Royale auto-play strategies.

Each strategy is data, so behaviour can be diffed and version-tagged instead of
being buried in if-statements. `Engine` interprets whichever version is loaded.
"""
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Strategy:
    version: str
    name: str
    notes: str
    # push
    giant_min_elixir: float = 8.0        # elixir needed to start a Giant push
    giant_max_enemy_units: int = 0       # only push when their side has <= N units
    giant_target: tuple = (400, 940)
    support_min_elixir: float = 3.0      # elixir to support a push
    # defence
    threat_y: int = 770                  # enemy bar below this line = our half
    defend_intercept_dy: int = 45        # place this far *behind* the threat
    tank_bar_width: int = 30             # bar width that counts as a tank
    # spells
    arrows_min_targets: int = 3
    fireball_min_targets: int = 2
    fireball_min_elixir: float = 8.0
    cluster_px: int = 120
    # economy
    elixir_reserve: float = 2.0          # never go below this when defending
    cycle_at: float = 9.5                # dump a cheap card at this elixir
    cycle_target: tuple = (250, 900)     # where a cycle card goes
    # counterpush
    counterpush: bool = False
    counterpush_min_elixir: float = 4.0
    counterpush_unit_y: int = 620        # our unit above this y = it is attacking

    def to_dict(self):
        return asdict(self)


V1 = Strategy(
    version="1.0.0",
    name="timer-push",
    notes="No sensing. Cycles when elixir caps and sends Giant on a timer. Lost every regulation match.",
    giant_min_elixir=8.0,
    giant_max_enemy_units=99,
)

V2 = Strategy(
    version="2.0.0",
    name="defend-first",
    notes="Adds moving-HP-bar unit sensing (static suppression) and threat-routed defence. Reached overtime.",
    giant_max_enemy_units=0,
)

V3 = Strategy(
    version="3.0.0",
    name="counterpush-and-spells",
    notes="v2 + counterpush off a surviving defender, Arrows/Fireball on clustered units, "
          "elixir reserve while a threat exists, and a lower push threshold when their side is empty.",
    giant_min_elixir=7.0,
    giant_max_enemy_units=0,
    giant_target=(400, 900),
    threat_y=770,
    defend_intercept_dy=40,
    tank_bar_width=28,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=7.5,
    cluster_px=130,
    elixir_reserve=2.0,
    cycle_at=9.5,
    counterpush=True,
    counterpush_min_elixir=4.0,
    counterpush_unit_y=620,
)

V31 = Strategy(
    version="3.1.0",
    name="lane-pressure",
    notes="v3 + looser push gate (push past up to 2 enemy units instead of 0), a fixed left-lane "
          "Giant target, earlier counterpush support, and cycle cards placed forward at the bridge so "
          "elixir at the cap becomes pressure instead of a wasted dump.",
    giant_min_elixir=7.0,
    giant_max_enemy_units=2,
    giant_target=(330, 900),
    threat_y=770,
    defend_intercept_dy=40,
    tank_bar_width=28,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=7.5,
    cluster_px=130,
    elixir_reserve=2.0,
    cycle_at=9.0,
    cycle_target=(330, 820),
    counterpush=True,
    counterpush_min_elixir=3.0,
    counterpush_unit_y=700,
)

V32 = Strategy(
    version="3.2.0",
    name="patient-counter",
    notes="v3.1 + discipline: pushes only at near-full elixir, cycles at the BACK so capped elixir is "
          "never spent feeding the opponent, and counterpushes behind a surviving defender instead of "
          "starting fresh pushes.",
    giant_min_elixir=9.5,
    giant_max_enemy_units=0,
    giant_target=(330, 900),
    threat_y=770,
    defend_intercept_dy=45,
    tank_bar_width=28,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=9.0,
    cluster_px=130,
    elixir_reserve=3.0,
    cycle_at=10.0,
    cycle_target=(400, 1010),
    counterpush=True,
    counterpush_min_elixir=3.5,
    counterpush_unit_y=780,
)

REGISTRY = {s.version.split(".")[0]: s for s in (V1, V2, V3)}
REGISTRY["3.1"] = V31
REGISTRY["3.2"] = V32


def get(version: str) -> Strategy:
    key = version.lstrip("v")
    if key in REGISTRY:
        return REGISTRY[key]
    for s in REGISTRY.values():
        if s.version == key or s.name == key:
            return s
    raise KeyError(f"unknown strategy version: {version}")
