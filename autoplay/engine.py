"""Decision engine v1: push on elixir threshold, cycle at cap. No sensing."""
from typing import Optional

SAFE = (250, 900)


def _pick(hand, name_part, max_cost=None):
    for h in hand:
        if name_part.lower() in h["name"].lower():
            if max_cost is None or h["cost"] <= max_cost:
                return h
    return None


def decide(state, s) -> Optional[dict]:
    e = state["elixir"]
    hand = state["hand"]
    if e is None or not hand:
        return None
    cheapest = min(hand, key=lambda h: h["cost"])
    giant = _pick(hand, "Giant", e)
    if giant and e >= s.giant_min_elixir:
        return {"card": giant, "target": s.giant_target,
                "reason": f"PUSH Giant (elixir {e})"}
    if e >= s.cycle_at:
        return {"card": cheapest, "target": SAFE, "reason": f"CYCLE at {e} elixir"}
    return None
