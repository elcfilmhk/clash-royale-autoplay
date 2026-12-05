"""Strategy ladder v3 — one card added per step, with elixir RESERVED for the win condition.

Bugs fixed vs v2:
  * v2 cycled every cheap troop as soon as it was affordable, so elixir never reached 9.5 and the
    Giant (5 elixir) never left the hand. The policy now reserves elixir for the win condition.
  * spells had no reachable trigger; now they fire on clusters or on a nearly-dead tower.
Each policy carries `.stats`, so the experiment can assert that the card a step claims to add is
actually played — an invalid step must never be reported as a result.
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import sim as S

GIANT_RESERVE = 4.0      # elixir held back while the win condition is in hand
PUSH_AT = 8.6


def cost(n):
    return S.card_info(n)["elixir"]


def in_hand(v, n):
    return n in [h["name"] for h in v.me["hand"]]


def my_troops(v):
    return [u for u in v.my_units if u["kind"] == "TROOP"]


def foe_troops(v):
    return [u for u in v.foe_units if u["kind"] == "TROOP"]


def in_my_half(v, u):
    return (u["ty"] < 16) if v.team == 0 else (u["ty"] > 16)


def back_cell(v, lane):
    return (6.0 if lane == 0 else 12.0, 4.2 if v.team == 0 else 27.8)


def place(v, lane, card, placement=None):
    """x from the lane, y from the corpus median for this card (falls back to the old constant).

    The placement table is written in TEAM 0 coordinates (own-half tiles, 4.2 = our back wall). Half of every
    evaluated match is played with the sides swapped, so a table entry must be mirrored for team 1 - without the
    mirror the swapped-side matches deploy onto the wrong half of the board, and the policy looks 50 points worse
    than it is. Every placement comparison before this fix was measured with that bug in it.
    """
    x = 6.0 if lane == 0 else 12.0
    y = placement.get(card) if placement else None
    if y is None:
        y = 4.2 if v.team == 0 else 27.8
    elif v.team == 1:
        y = 32.0 - y
    return (x, y)


def lane_of(tx):
    return 0 if tx < 9 else 1


def weakest_lane(v):
    ts = [u for u in v.foe_towers if u["tower_slot"] in (1, 2)]
    if len(ts) < 2:
        return 0
    return lane_of(min(ts, key=lambda u: u["hp"])["tx"])


def front_of(v, foe, tiles=0.8):
    off = -tiles if v.team == 0 else tiles
    return (foe["tx"], foe["ty"] + off)


def behind(v, unit, tiles=1.1):
    off = tiles if v.team == 0 else -tiles
    return (unit["tx"], unit["ty"] + off)


# placement fitted from the replay corpus (docs/PLACEMENT.md): own-frame y where 0 is our back wall and
# 16 is the river. The sim's team-0 half uses the same orientation, and check_deploy allows y <= 13.
CORPUS_Y = {"Giant": 13.0, "MiniPekka": 13.0, "Knight": 11.5, "Minions": 12.0, "Skeletons": 11.0,
            "Archers": 7.0, "Musketeer": 7.0, "BarbarianHut": 8.0, "GoblinHut": 8.0}


def make_policy(support=(), spells=(), defence=(), counter=(), push_card="Giant",
                name="", use_push=True, allowed=None, placement=None):
    """`allowed` = the cards this step has unlocked; None means the whole deck is available."""
    allowed = set(allowed) if allowed is not None else None
    stats = {}

    def log(k):
        stats[k] = stats.get(k, 0) + 1

    def p(team, st, v, rng):
        e = v.me["elixir"]
        hand = [h["name"] for h in v.me["hand"] if allowed is None or h["name"] in allowed]
        troops = my_troops(v)
        foes = foe_troops(v)
        big = [u for u in troops if u["card"] == push_card]

        # 1. spell value -------------------------------------------------------
        for s in spells:
            if s not in hand or e + 1e-9 < cost(s):
                continue
            need = 3 if s == "Arrows" else 2
            if len(foes) >= need:
                cx = sum(f["tx"] for f in foes) / len(foes)
                cy = sum(f["ty"] for f in foes) / len(foes)
                log(f"cast:{s}")
                return (s, cx, cy)
            low = [t for t in v.foe_towers if t["tower_slot"] in (1, 2) and t["hp"] < 400]
            if low:
                log(f"cast:{s}:finish")
                return (s, low[0]["tx"], low[0]["ty"])

        # 2. defend ------------------------------------------------------------
        threats = [f for f in foes if in_my_half(v, f)]
        if threats:
            threats.sort(key=lambda u: u["ty"] if v.team == 0 else -u["ty"])
            for c in defence:
                if c in hand and e + 1e-9 >= cost(c):
                    log(f"defend:{c}")
                    return (c,) + front_of(v, threats[0])

        # 3. the win condition -------------------------------------------------
        if use_push and push_card in hand:
            if e + 1e-9 >= PUSH_AT and not foes:
                lane = weakest_lane(v)
                log(f"push:{push_card}")
                return (push_card,) + place(v, lane, push_card, placement)
            if e + 1e-9 >= cost(push_card) and big:
                log(f"push:{push_card}:second")
                return (push_card,) + place(v, lane_of(big[0]["tx"]), push_card, placement)

        # 4. support the push --------------------------------------------------
        if big:
            for c in support:
                if c in hand and e + 1e-9 >= cost(c):
                    log(f"support:{c}")
                    return (c,) + behind(v, big[0])

        # 5. counterpush -------------------------------------------------------
        survivors = [u for u in troops if in_my_half(v, u)]
        if survivors and (foes or e < 5):
            for c in counter:
                if c in hand and e + 1e-9 >= cost(c) + 1:
                    log(f"counter:{c}")
                    return (c,) + behind(v, survivors[0])

        # 6. cycle, never breaking the reserve --------------------------------
        cheap = [h for h in v.me["hand"] if h["kind"] == "TROOP"
                 and (allowed is None or h["name"] in allowed)]
        if not cheap:
            log("idle:none")
            return None
        cheap.sort(key=lambda h: h["cost"])
        for h in cheap:
            if e + 1e-9 < h["cost"]:
                continue
            reserve = GIANT_RESERVE if (use_push and push_card in hand) else 0.0
            if e - h["cost"] < reserve:
                continue
            log(f"cycle:{h['name']}")
            return (h["name"],) + place(v, rng.choice([0, 1]), h["name"], placement)
        log("idle:reserve")
        return None

    p.stats = stats
    p.name = name
    return p


SUP = ("Knight", "Valkyrie", "MiniPekka", "Minions")
ALL = ("Knight", "Firecracker", "Minions", "Arrows", "Fireball", "Giant", "MiniPekka", "Valkyrie")


def reference():
    """A fixed, fully-unlocked opponent of the same family — the yardstick for every step."""
    return make_policy(support=SUP, spells=("Fireball", "Arrows"),
                       defence=("Knight", "Valkyrie"), counter=("MiniPekka", "Valkyrie"),
                       allowed=ALL, name="REF")


def ladder():
    """Role ladder: every card is playable (cycle), and each step gives ONE card its real job.
    This is the honest version of "build the strategy one card at a time" for a fixed 8-card deck:
    you cannot remove cards, but you can decide which ones carry the plan."""
    return [
        ("S0 cycle", make_policy(allowed=ALL, use_push=False, name="S0")),
        ("S1 +Giant", make_policy(allowed=ALL, name="S1")),
        ("S2 +Knight", make_policy(allowed=ALL, support=("Knight",), name="S2")),
        ("S3 +Valkyrie", make_policy(allowed=ALL, support=("Knight", "Valkyrie"), name="S3")),
        ("S4 +Firecracker", make_policy(allowed=ALL, support=("Knight", "Valkyrie", "Firecracker"),
                                        name="S4")),
        ("S5 +MiniPekka", make_policy(allowed=ALL, support=("Knight", "Valkyrie", "Firecracker"),
                                      counter=("MiniPekka",), name="S5")),
        ("S6 +Fireball", make_policy(allowed=ALL, support=("Knight", "Valkyrie", "Firecracker"),
                                     counter=("MiniPekka",), spells=("Fireball",), name="S6")),
        ("S7 +Arrows", make_policy(allowed=ALL, support=("Knight", "Valkyrie", "Firecracker"),
                                   counter=("MiniPekka",), spells=("Fireball", "Arrows"), name="S7")),
        ("S8 +defence", make_policy(allowed=ALL, support=("Knight", "Valkyrie", "Firecracker"),
                                    counter=("MiniPekka",), spells=("Fireball", "Arrows"),
                                    defence=("Knight", "Valkyrie"), name="S8")),
    ]
