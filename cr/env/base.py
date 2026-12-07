"""Environment protocol and the one deploy-legality filter used by both adapters."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from typing import Any, Protocol

from cr.contract import NOOP, Action, Obs

CheckDeploy = Callable[[int, float, float], int | bool]


class Env(Protocol):
    def reset(self, seed: int) -> Obs: ...

    def observe(self) -> Obs: ...

    def legal_actions(self) -> tuple[Action, ...]: ...

    def step(self, action: Action | None) -> tuple[Obs, float, bool, dict[str, Any]]: ...


def grid_candidates(team: int, step: float = 1.0) -> tuple[tuple[float, float], ...]:
    """Enumerate candidate centre points across the arena; ``check_deploy`` remains the authority."""
    del team
    y_lo, y_hi = 1.0, 31.0
    xs = [1.0 + i * step for i in range(int((17.0 - 1.0) / step) + 1)]
    ys = [y_lo + i * step for i in range(int((y_hi - y_lo) / step) + 1)]
    return tuple((round(x, 6), round(y, 6)) for y in ys for x in xs)


def filter_legal_actions(
    obs: Obs,
    candidates: Iterable[tuple[float, float]],
    check_deploy: CheckDeploy,
    card_costs: Callable[[str], float],
) -> tuple[Action, ...]:
    """Return deploy actions accepted by ``check_deploy`` for affordable hand slots.

    ``check_deploy`` follows RoyaleSim semantics: ``0`` means legal. The helper deliberately treats only
    zero as accepted because the result is an integer reason code, not a boolean.
    """
    if obs.my_elixir is None:
        return ()
    points: Sequence[tuple[float, float]] = tuple(candidates)
    out: list[Action] = []
    for slot, card in enumerate(obs.my_hand):
        try:
            cost = float(card_costs(card))
        except Exception:
            continue
        if cost > float(obs.my_elixir) + 1e-9:
            continue
        for tx, ty in points:
            try:
                reason = check_deploy(slot, tx, ty)
            except Exception:
                continue
            if reason is not None and int(reason) == 0:
                out.append(Action(slot=slot, tx=tx, ty=ty))
    return tuple(out)


def is_noop(action: Action | None) -> bool:
    return action is None or action == NOOP or action.is_noop
