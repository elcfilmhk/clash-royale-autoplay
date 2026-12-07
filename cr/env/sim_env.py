"""RoyaleSim environment exposing the shared ``Obs``/``Action`` contract."""
from __future__ import annotations

import os
import sys
from collections.abc import Iterable
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SIMLAB = os.path.join(ROOT, "simlab")
for path in (ROOT, SIMLAB):
    if path not in sys.path:
        sys.path.insert(0, path)

import sim as S  # noqa: E402

from cr.contract import (  # noqa: E402
    MAX_UNITS,
    Action,
    Obs,
    UnitObs,
    canonical_card_name,
)
from cr.env.base import filter_legal_actions, grid_candidates, is_noop  # noqa: E402

LIVE_QUALITY = {
    "battle": 1.0,
    "elixir": 0.9,
    "units": 0.6,
    "tower_hp": 0.8,
    "foe_elixir": 0.0,
    "foe_hand": 0.0,
}
FULL_QUALITY = {
    "battle": 1.0,
    "elixir": 1.0,
    "units": 1.0,
    "tower_hp": 1.0,
    "foe_elixir": 1.0,
    "foe_hand": 1.0,
}


def _unit_sort_key(unit: UnitObs) -> tuple[Any, ...]:
    return (unit.team, unit.card, round(unit.tx, 6), round(unit.ty, 6))


def observation_from_sim_state(
    state: dict[str, Any],
    team: int = 0,
    *,
    degrade: str = "none",
    foe_deck_seen: Iterable[str] = (),
    tick: int | None = None,
) -> Obs:
    """Map ``simlab.sim.Sim.state()`` into the shared observation schema."""
    if degrade not in ("none", "live", "live+dropout"):
        raise ValueError(f"unknown degrade mode: {degrade}")
    me = state["players"][team]
    foe = state["players"][1 - team]

    units: list[UnitObs] = []
    for raw in state.get("units", []):
        if raw.get("card") is None or raw.get("kind") not in ("TROOP", "BUILDING"):
            continue
        masked = degrade != "none"
        units.append(
            UnitObs(
                team=int(raw["team"]),
                card=canonical_card_name(raw["card"]) or raw["card"],
                tx=round(float(raw["tx"]), 6),
                ty=round(float(raw["ty"]), 6),
                hp=None if masked else round(float(raw["hp"]), 6),
                max_hp=None if masked else round(float(raw["max_hp"]), 6),
                flying=None if masked else bool(raw["flying"]),
                level=None if masked else int(raw["level"]),
            )
        )
    units.sort(key=_unit_sort_key)

    seen = set(foe_deck_seen)
    seen.update(u.card for u in units if u.team != team)
    masked = degrade != "none"
    return Obs(
        tick=int(state["tick"] if tick is None else tick),
        overtime=bool(state.get("overtime", False)),
        my_elixir=float(me["elixir"]),
        my_hand=tuple(canonical_card_name(h["name"]) or h["name"] for h in me["hand"]),
        my_next=None if masked else canonical_card_name(me.get("next_card")),
        my_tower_hp=tuple(round(float(v), 6) for v in me["tower_hp"]),
        foe_tower_hp=tuple(round(float(v), 6) for v in foe["tower_hp"]),
        units=tuple(units[:MAX_UNITS]),
        foe_elixir=None if masked else float(foe["elixir"]),
        foe_hand=None if masked else tuple(canonical_card_name(h["name"]) or h["name"] for h in foe["hand"]),
        foe_deck_seen=tuple(sorted(seen)),
        source="sim",
        quality=dict(LIVE_QUALITY if masked else FULL_QUALITY),
    )


class SimEnv:
    """Thin stateful adapter around ``simlab.sim.Sim``."""

    def __init__(
        self,
        *,
        team: int = 0,
        deck: list[str] | None = None,
        opponent_deck: list[str] | None = None,
        seed: int = 0,
        degrade: str = "none",
        candidate_step: float = 1.0,
        command_delay_ticks: int = 0,
    ) -> None:
        self.team = team
        self.deck = list(deck or S.OWNED_DECK)
        self.opponent_deck = list(opponent_deck or S.OWNED_DECK)
        self.degrade = degrade
        self.candidate_step = candidate_step
        self.command_delay_ticks = command_delay_ticks
        self.seed = seed
        self.game: S.Sim | None = None
        self._foe_deck_seen: set[str] = set()
        self._new_game(seed)

    def _new_game(self, seed: int) -> None:
        self.seed = int(seed)
        self.game = S.Sim(
            deck_a=self.deck,
            deck_b=self.opponent_deck,
            seed=self.seed,
            command_delay_ticks=self.command_delay_ticks,
        )
        self._foe_deck_seen.clear()

    def reset(self, seed: int | None = None) -> Obs:
        self._new_game(self.seed if seed is None else seed)
        return self.observe()

    def observe(self, degrade: str | None = None) -> Obs:
        if self.game is None:
            raise RuntimeError("environment is not initialised")
        state = self.game.state()
        obs = observation_from_sim_state(
            state,
            self.team,
            degrade=degrade or self.degrade,
            foe_deck_seen=self._foe_deck_seen,
        )
        self._foe_deck_seen.clear()
        self._foe_deck_seen.update(obs.foe_deck_seen)
        return obs

    def legal_actions(
        self,
        candidates: Iterable[tuple[float, float]] | None = None,
    ) -> tuple[Action, ...]:
        if self.game is None:
            raise RuntimeError("environment is not initialised")
        obs = self.observe()
        points = tuple(candidates) if candidates is not None else grid_candidates(self.team, self.candidate_step)

        def check(slot: int, tx: float, ty: float) -> int:
            x, y = int(tx * S.TILE), int(ty * S.TILE)
            return int(self.game.b.check_deploy(self.team, slot, x, y))

        return filter_legal_actions(obs, points, check, lambda card: S.card_info(card)["elixir"])

    def step(self, action: Action | None = None, ticks: int = 1) -> tuple[Obs, float, bool, dict[str, Any]]:
        if self.game is None:
            raise RuntimeError("environment is not initialised")
        before = self.game.state()
        me_before = before["players"][self.team]
        foe_before = before["players"][1 - self.team]
        command = []
        reason = "NOOP"
        if not is_noop(action):
            assert action is not None
            x, y = int(action.tx * S.TILE), int(action.ty * S.TILE)
            reason_code = int(self.game.b.check_deploy(self.team, action.slot, x, y))
            reasons = S.royalesim.DEPLOY_REASONS
            reason = reasons[reason_code] if 0 <= reason_code < len(reasons) else str(reason_code)
            if reason_code == 0:
                command = [(self.team, action.slot, x, y)]
        self.game.step(command, max(1, int(ticks)))
        after = self.game.state()
        me_after = after["players"][self.team]
        foe_after = after["players"][1 - self.team]
        info = {
            "tower_dealt": float(sum(foe_before["tower_hp"]) - sum(foe_after["tower_hp"])),
            "tower_lost": float(sum(me_before["tower_hp"]) - sum(me_after["tower_hp"])),
            "elixir_spent": float(me_before["elixir"] - me_after["elixir"]),
            "crowns": int(me_after["crowns"]),
            "accepted": bool(command),
            "reason": reason,
        }
        obs = self.observe()
        return obs, 0.0, bool(after.get("game_over")), info
