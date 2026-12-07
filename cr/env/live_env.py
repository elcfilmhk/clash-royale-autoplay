"""Read-only live sensor adapter for the shared observation/action contract."""
from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from cr.contract import (
    MAX_UNITS,
    Action,
    Obs,
    UnitObs,
    canonical_card_name,
    screen_to_tile,
)
from cr.env.base import filter_legal_actions, grid_candidates

FULL_TOWER_HP = (4824.0, 3052.0, 3052.0)
LIVE_QUALITY = {
    "elixir": 0.9,
    "units": 0.6,
    "tower_hp": 0.8,
    "foe_elixir": 0.0,
    "foe_hand": 0.0,
}


def _tower_row(
    bars: Iterable[dict[str, Any]] | None,
    *,
    max_hp: tuple[float, float, float] = FULL_TOWER_HP,
) -> tuple[float | None, float | None, float | None]:
    row: list[float | None] = [None, None, None]
    for bar in bars or ():
        slot = bar.get("slot")
        if slot is None:
            slot = 1 if float(bar.get("x", 400)) < 400 else 2
        slot = int(slot)
        if slot not in (0, 1, 2):
            continue
        width = float(bar.get("w", 0.0))
        row[slot] = round(max(0.0, min(float(max_hp[slot]), float(max_hp[slot]) * width / 83.0)), 6)
    return tuple(row)


def _screen_unit(raw: dict[str, Any], *, team: int, ours: bool) -> UnitObs | None:
    card = canonical_card_name(raw.get("name") or raw.get("card"))
    if not card or "x" not in raw or "y" not in raw:
        return None
    tx, ty = screen_to_tile(float(raw["x"]), float(raw["y"]))
    return UnitObs(
        team=team if ours else 1 - team,
        card=card,
        tx=round(tx, 6),
        ty=round(ty, 6),
        hp=None,
        max_hp=None,
        flying=None,
        level=None,
    )


def _dedupe(units: Iterable[UnitObs]) -> list[UnitObs]:
    out: list[UnitObs] = []
    for unit in units:
        duplicate = any(
            old.team == unit.team
            and old.card == unit.card
            and abs(old.tx - unit.tx) <= 0.25
            and abs(old.ty - unit.ty) <= 0.25
            for old in out
        )
        if not duplicate:
            out.append(unit)
    out.sort(key=lambda u: (u.team, u.card, round(u.tx, 6), round(u.ty, 6)))
    return out[:MAX_UNITS]


def observation_from_senses(
    senses: dict[str, Any],
    *,
    enemy_units: Iterable[dict[str, Any]] | None = None,
    team: int = 0,
    tick: int | None = None,
    foe_deck_seen: Iterable[str] = (),
    tower_max_hp: tuple[float, float, float] = FULL_TOWER_HP,
) -> Obs:
    """Build an ``Obs`` from one ``Senses.read()`` result plus ONNX enemy detections."""
    hand = sorted(senses.get("hand") or [], key=lambda h: h.get("slot", 0))
    units: list[UnitObs] = []
    for raw in senses.get("all_units") or ():
        unit = _screen_unit(raw, team=team, ours=(raw.get("side") == "ours"))
        if unit is not None:
            units.append(unit)
    for raw in enemy_units or ():
        unit = _screen_unit(raw, team=team, ours=False)
        if unit is not None:
            units.append(unit)
    units = _dedupe(units)
    elixir = senses.get("elixir")
    our_towers = senses.get("our_towers") or ()
    foe_towers = senses.get("enemy_towers") or ()
    # Card-detail and deck screens can produce a phantom hand and tower-like UI artwork. A real battle frame
    # must have readable elixir or at least one tracked unit; decorative bars alone are not enough.
    battle_active = bool(elixir is not None or units)
    if not battle_active:
        units = []

    seen = set(foe_deck_seen)
    seen.update(u.card for u in units if u.team != team)
    elapsed = float(senses.get("elapsed") or 0.0)
    quality = dict(LIVE_QUALITY)
    quality["battle"] = 1.0 if battle_active else 0.0
    return Obs(
        tick=int(round(elapsed * 20) if tick is None else tick),
        overtime=bool(senses.get("overtime", False)) if battle_active else False,
        my_elixir=None if elixir is None else float(elixir),
        my_hand=(tuple(canonical_card_name(h.get("name")) or h.get("name")
                       for h in hand if h.get("name")) if battle_active else ()),
        my_next=None,
        my_tower_hp=_tower_row(our_towers, max_hp=tower_max_hp) if battle_active else (None, None, None),
        foe_tower_hp=_tower_row(foe_towers, max_hp=tower_max_hp) if battle_active else (None, None, None),
        units=tuple(units),
        foe_elixir=None,
        foe_hand=None,
        foe_deck_seen=tuple(sorted(seen)),
        source="live",
        quality=quality,
    )


class LiveEnv:
    """Read-only environment wrapper; the runner keeps ownership of touch injection."""

    def __init__(
        self,
        *,
        team: int = 0,
        senses_reader: Callable[[], dict[str, Any]] | None = None,
        enemy_reader: Callable[[], Iterable[dict[str, Any]]] | None = None,
        candidate_step: float = 1.0,
        tower_max_hp: tuple[float, float, float] = FULL_TOWER_HP,
    ) -> None:
        self.team = team
        self.senses_reader = senses_reader
        self.enemy_reader = enemy_reader
        self.candidate_step = candidate_step
        self.tower_max_hp = tower_max_hp
        self._senses: dict[str, Any] | None = None
        self._enemy_units: Iterable[dict[str, Any]] = ()
        self._tick: int | None = None
        self._foe_deck_seen: set[str] = set()

    @classmethod
    def from_runner(
        cls,
        runner: Any,
        *,
        team: int = 0,
        candidate_step: float = 1.0,
        tower_max_hp: tuple[float, float, float] = FULL_TOWER_HP,
    ) -> "LiveEnv":
        """Attach the adapter to the existing runner without taking ownership of its device connection."""
        return cls(
            team=team,
            senses_reader=lambda: runner.sen.read(runner.snap()),
            candidate_step=candidate_step,
            tower_max_hp=tower_max_hp,
        )

    def update(
        self,
        senses: dict[str, Any],
        *,
        enemy_units: Iterable[dict[str, Any]] = (),
        tick: int | None = None,
    ) -> Obs:
        self._senses = senses
        self._enemy_units = tuple(enemy_units)
        self._tick = tick
        return self.observe()

    def reset(self, seed: int = 0) -> Obs:
        del seed
        return self.observe()

    def observe(self) -> Obs:
        if self.senses_reader is not None:
            self._senses = self.senses_reader()
        if self.enemy_reader is not None:
            self._enemy_units = tuple(self.enemy_reader())
        if self._senses is None:
            raise RuntimeError("no live sensor frame is available")
        obs = observation_from_senses(
            self._senses,
            enemy_units=self._enemy_units,
            team=self.team,
            tick=self._tick,
            foe_deck_seen=self._foe_deck_seen,
            tower_max_hp=self.tower_max_hp,
        )
        self._foe_deck_seen.clear()
        self._foe_deck_seen.update(obs.foe_deck_seen)
        return obs

    def legal_actions(
        self,
        check_deploy: Callable[[int, float, float], int | bool],
        card_costs: Callable[[str], float],
        candidates: Iterable[tuple[float, float]] | None = None,
    ) -> tuple[Action, ...]:
        obs = self.observe()
        points = tuple(candidates) if candidates is not None else grid_candidates(self.team, self.candidate_step)
        return filter_legal_actions(obs, points, check_deploy, card_costs)

    def step(self, action: Action | None = None) -> tuple[Obs, float, bool, dict[str, Any]]:
        del action
        raise NotImplementedError("LiveEnv is read-only; autoplay.runner owns touch injection")
