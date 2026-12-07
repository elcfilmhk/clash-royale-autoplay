"""Factories for the policies and decks available to the offline league."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from typing import Callable

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SIMLAB = os.path.join(ROOT, "simlab")
for path in (ROOT, SIMLAB):
    if path not in sys.path:
        sys.path.insert(0, path)

import live_policies as LP  # noqa: E402
import opponents as OPP  # noqa: E402
import strategies as ST  # noqa: E402

Policy = Callable
PolicyFactory = Callable[[], Policy]


@dataclass(frozen=True)
class OpponentSpec:
    name: str
    policy_factory: PolicyFactory
    deck: tuple[str, ...]
    kind: str = "policy"

    def make(self) -> Policy:
        return self.policy_factory()


def cycle_control(name: str = "cycle") -> OpponentSpec:
    return OpponentSpec(
        name=name,
        policy_factory=lambda: ST.make_policy(allowed=ST.ALL, use_push=False, name=name),
        deck=tuple(LP.OUR_DECK),
    )


def reference(name: str = "reference") -> OpponentSpec:
    return OpponentSpec(
        name=name,
        policy_factory=lambda: ST.reference(),
        deck=tuple(ST.ALL),
        kind="reference",
    )


def archetype_opponent(name: str) -> OpponentSpec:
    return OpponentSpec(
        name=f"archetype:{name}",
        policy_factory=lambda: OPP.make_archetype(name),
        deck=tuple(OPP.ARCHETYPES[name]["deck"]),
        kind="archetype",
    )


def noop(name: str = "noop") -> OpponentSpec:
    def factory() -> Policy:
        def policy(team, state, view, rng):
            del team, state, view, rng
            return None

        policy.name = name
        policy.stats = {}
        return policy

    return OpponentSpec(name=name, policy_factory=factory, deck=tuple(LP.OUR_DECK), kind="negative-control")


def default_pool() -> list[OpponentSpec]:
    return [
        cycle_control(),
        reference(),
        archetype_opponent("air"),
        archetype_opponent("beatdown"),
        noop(),
    ]
