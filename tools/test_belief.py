"""Acceptance checks for the public-information opponent belief state."""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for path in (ROOT, os.path.join(ROOT, "simlab")):
    if path not in sys.path:
        sys.path.insert(0, path)

import runner as R  # noqa: E402
import sim as S  # noqa: E402
import strategies as ST  # noqa: E402
from cr.belief import OpponentBelief  # noqa: E402

FAILED: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILED.append(name)


def test_synthetic_elixir() -> None:
    belief = OpponentBelief(deck=tuple(ST.ALL))
    belief.advance(112)                       # 5 + 2 elixir
    belief.observe_play(112, "Knight", 3)
    check("observed spend is subtracted", abs(belief.elixir - 4.0) < 1e-9, f"{belief.elixir}")
    belief.advance(168)                       # +1 elixir
    check("regeneration uses 2.8 s per elixir", abs(belief.elixir - 5.0) < 1e-9, f"{belief.elixir}")
    belief.reset()
    check("reset restores the opening bar", belief.elixir == 5.0 and not belief.seen_cards)


def test_hand_constraint() -> None:
    belief = OpponentBelief(deck=tuple(ST.ALL))
    for i, card in enumerate(("Knight", "Archers", "Minions", "Giant")):
        belief.observe_play(i + 1, card, 3)
    blocked = {"Knight", "Archer", "Minions", "Giant"}
    check("last four plays are blocked from the inferred hand",
          set(belief.blocked_cards) == blocked and not (set(belief.possible_hand_pool) & blocked))


def run_sim_matches(n: int, max_ticks: int = 800) -> tuple[float, int]:
    worst = 0.0
    samples = 0
    for seed in range(n):
        game = S.Sim(deck_a=ST.ALL, deck_b=ST.ALL, seed=seed, command_delay_ticks=0)
        policy_a = ST.make_policy(allowed=ST.ALL, use_push=False, name="a")
        policy_b = ST.make_policy(allowed=ST.ALL, use_push=False, name="b")
        belief = OpponentBelief(deck=tuple(S.OWNED_DECK))
        for _ in range(max_ticks):
            state = game.state()
            if state["game_over"]:
                break
            decisions = {}
            for team, policy in ((0, policy_a), (1, policy_b)):
                tv = R.View(game, team)
                act = policy(team, state, tv, __import__("random").Random(seed * 10000 + state["tick"] + team))
                if not act:
                    continue
                card, tx, ty = act
                names = [h["name"] for h in tv.me["hand"]]
                if card not in names:
                    continue
                slot = names.index(card)
                cost = S.card_info(card)["elixir"]
                x, y = int(tx * S.TILE), int(ty * S.TILE)
                if tv.me["elixir"] + 1e-9 >= cost and game.legal(team, slot, x, y):
                    decisions[team] = (card, slot, cost, x, y)
            commands = [(team, d[1], d[3], d[4]) for team, d in decisions.items()]
            tick = state["tick"] + 1
            belief.advance(tick, state.get("elixir_mult", 1.0))
            if 1 in decisions:
                card, _, cost, _, _ = decisions[1]
                belief.observe_play(tick, card, cost, multiplier=state.get("elixir_mult", 1.0))
            if commands:
                game.step(commands, 1)
            else:
                game.step([], 1)
            truth = game.state()["players"][1]["elixir"]
            error = abs(belief.elixir - truth)
            worst = max(worst, error)
            samples += 1
    return worst, samples


def test_200_match_accuracy() -> None:
    n = int(os.environ.get("N_BELIEF_MATCHES", "200"))
    worst, samples = run_sim_matches(n)
    check(f"elixir stays within ±1.0 over {n} sim matches",
          worst <= 1.0, f"worst={worst:.3f}, samples={samples}")


TEST_FUNCTIONS = [test_synthetic_elixir, test_hand_constraint, test_200_match_accuracy]


def run_all(n_matches: int | None = None) -> int:
    FAILED.clear()
    if n_matches is not None:
        os.environ["N_BELIEF_MATCHES"] = str(n_matches)
    for test in TEST_FUNCTIONS:
        test()
    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed: {', '.join(FAILED)}")
        return 1
    print("all belief checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_all())
