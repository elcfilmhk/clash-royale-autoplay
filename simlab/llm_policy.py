"""Model-driven policy: a language model picks (card, cell) from a compact text state.

This is the Jev-style decision interface: one call per decision, JSON out, no vision.
Providers:
  * ollama  -> http://127.0.0.1:11434/api/chat   (local: qwen3.5:9b, gemma4:26b, ...)
  * openai  -> any OpenAI-compatible /chat/completions (remote)
Falls back to a teacher policy if the call fails or exceeds `timeout`, so a bad model degrades
into the rule policy instead of stalling the match.
"""
import json, os, re, time, urllib.request

TILE = 18000
CARDS = ["Knight", "Firecracker", "Minions", "Arrows", "Fireball", "Giant", "MiniPekka", "Valkyrie"]
COST = {"Knight": 3, "Firecracker": 3, "Minions": 3, "Arrows": 3, "Fireball": 4, "Giant": 5,
        "MiniPekka": 4, "Valkyrie": 4}

SYSTEM = """You are a Clash Royale expert playing a real match. You command the BLUE side (bottom half).
Answer with ONE JSON object and nothing else:
{"card": "<one of your hand>", "x": <1-17>, "y": <1-31>}
Rules: x is the arena column (left 1 -> right 17), y is the row (bottom 1 -> top 31).
BLUE may only place troops at y 4-15 (its own half). Spells may be placed anywhere.
Giant is the win condition: place him at the back (y 4-5) when elixir is 9-10, then support behind him.
Defend close to their troops, on your side of the river (y < 16). Do not waste spells on single units.
Never answer with a card that is not in your hand or that you cannot afford."""


def render(v, team):
    """Compact state description, ~12 lines."""
    me = v.players[team]
    foe = v.players[1 - team]
    mine = [u for u in v.units if u["team"] == team and u["kind"] == "TROOP"]
    theirs = [u for u in v.units if u["team"] != team and u["kind"] == "TROOP"]
    my_tow = [u for u in v.my_towers if u["tower_slot"] in (1, 2)]
    foe_tow = [u for u in v.foe_towers if u["tower_slot"] in (1, 2)]
    t = v.state["tick"] / 20.0
    lines = [
        f"time {int(t // 60)}:{int(t % 60):02d}  overtime={v.state.get('overtime')}",
        f"your elixir {me['elixir']:.1f}",
        "your hand: " + ", ".join(f"{h['name']}({h['cost']})" for h in me["hand"]),
        f"your crowns {me['crowns']}  their crowns {foe['crowns']}",
        "your towers: " + ", ".join(f"{'L' if u['tx'] < 9 else 'R'} {u['hp']:.0f}hp" for u in my_tow),
        "their towers: " + ", ".join(f"{'L' if u['tx'] < 9 else 'R'} {u['hp']:.0f}hp" for u in foe_tow),
        "your units: " + (", ".join(f"{u['card']} {u['hp']:.0f}hp@({u['tx']:.0f},{u['ty']:.0f})"
                                    for u in mine) or "none"),
        "enemy units: " + (", ".join(f"{u['card']} {u['hp']:.0f}hp@({u['tx']:.0f},{u['ty']:.0f})"
                                     for u in theirs) or "none"),
    ]
    return "\n".join(lines)


def _post(url, payload, timeout):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def ask_ollama(model, prompt, timeout=20, temperature=0.0):
    out = _post("http://127.0.0.1:11434/api/chat", {
        "model": model, "stream": False, "think": False, "format": "json",
        "options": {"temperature": temperature, "num_predict": 60, "num_ctx": 2048},
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
    }, timeout)
    return out["message"]["content"]


def ask_openai(base_url, api_key, model, prompt, timeout=30, temperature=0.0):
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions",
                                 data=json.dumps({
                                     "model": model, "temperature": temperature, "max_tokens": 80,
                                     "messages": [{"role": "system", "content": SYSTEM},
                                                  {"role": "user", "content": prompt}]}).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode())
    return d["choices"][0]["message"]["content"]


def parse(text):
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except Exception:
        return None
    card = d.get("card")
    try:
        x, y = float(d.get("x")), float(d.get("y"))
    except Exception:
        return None
    return card, x, y


def make_llm_policy(model="qwen3.5:9b", provider="ollama", fallback=None, base_url=None,
                    api_key=None, timeout=20, name=None):
    stats = {"calls": 0, "ok": 0, "bad_json": 0, "fallback": 0, "skipped": 0, "latency": []}

    def p(team, st, v, rng):
        # cheap gate: never pay for a model call we cannot act on
        me = v.players[team]
        if me["elixir"] < 4.0:
            stats["skipped"] += 1
            return fallback(team, st, v, rng) if fallback else None
        prompt = render(v, team)
        t0 = time.time()
        try:
            if provider == "ollama":
                raw = ask_ollama(model, prompt, timeout=timeout)
            else:
                raw = ask_openai(base_url, api_key, model, prompt, timeout=timeout)
            stats["calls"] += 1
            stats["latency"].append(time.time() - t0)
            act = parse(raw)
            if act is None:
                stats["bad_json"] += 1
            else:
                stats["ok"] += 1
                card, x, y = act
                names = [h["name"] for h in v.me["hand"]]
                if card in names and v.me["elixir"] + 1e-9 >= COST.get(card, 99):
                    x = max(1, min(17, x))
                    y = max(1, min(31, y))
                    if not (4 <= y <= 15):        # troops cannot be placed in the other half
                        y = 4.5 if y < 4 else 15.0
                    return (card, x, y)
        except Exception:
            stats["calls"] += 1
            if stats["latency"] or True:
                stats["latency"].append(time.time() - t0)
        stats["fallback"] += 1
        return fallback(team, st, v, rng) if fallback else None

    p.stats = stats
    p.name = name or f"llm:{model}"
    return p
