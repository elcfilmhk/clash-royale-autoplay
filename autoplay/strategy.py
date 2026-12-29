"""Versioned Clash Royale auto-play strategies.

Each strategy is data, so behaviour can be diffed and version-tagged instead of
being buried in if-statements. `Engine` interprets whichever version is loaded.
"""
from dataclasses import asdict, dataclass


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
    # Opening window. cycle_at is a "never leak elixir" rule for the mid-game, but at 0-20 s it reads as
    # "stand still while the opponent pushes": measured series losses had 7 deploys and 0 damage while the
    # wins had 16-65 deploys and 9.6k-13.8k damage. Inside this window the bot plays the cheapest card as
    # soon as it is affordable instead of waiting for a full bar.
    opening_seconds: float = 20.0
    opening_margin: float = 0.15         # affordability margin used inside the opening window (see runner)
    win_condition: str = "Giant"    # the card the strategy is built around (drives hold-for-wincon below)
    # v11.0: spawner pressure. A building placed on a clock keeps troops coming, which is how spawner decks
    # win: the opponent must answer the hut in one lane while the win condition pressures the other.
    hold_card: str = ""             # the card to bank elixir for (empty = use win_condition)
    spawner_card: str = ""          # "" = the rule is off
    spawner_interval: float = 0.0   # seconds between spawner placements
    spawner_target: tuple = (330, 760)

    wincon_card: str = "Giant"      # v10.0: the actual PUSH card. Was hard-coded to Giant, which meant a deck
                                    # without a Giant (battle-ram-bridge) could never push at all - the rule simply
                                    # never found its card and the bot only cycled and defended.
    hold_for_wincon: bool = True    # do not cycle away elixir that the win condition needs
    wincon_min_elixir: float = 9.0  # elixir the win condition needs before it may be played
    # How long the bot may bank elixir for the win condition before it spends the bar anyway.
    # Measured 2026-12-18: the old hard-coded 4.0 s was shorter than the 7.0 s it takes to climb
    # 7.0 -> 9.0 at 1x regen, so the hold ALWAYS expired before the push threshold and the win
    # condition was unreachable. Kept as a strategy field so it can be measured as an arm.
    wincon_hold_budget: float = 4.0
    cycle_target: tuple = (250, 900)     # where a cycle card goes
    cycle_min_gap: float = 0.0           # v7.24: min seconds between two CYCLE deploys
    same_card_gap: float = 0.0           # v7.25: min seconds before the same card may be deployed again
    max_deploys_per_min: float = 0.0     # v7.26: rolling 60 s cap on non-defence deploys (0 = off)
    max_defends_per_min: float = 16.0    # v7.26: separate, looser cap for DEFEND deploys
    use_corpus_placement: bool = False   # v8.0: PUSH/CYCLE use the fitted per-card tile
    one_crown_hold: bool = False         # v8.0: after taking a tower, defend instead of pushing
    cycle_memory: int = 0                # v9.0: a card cannot return for this many plays (deck cycles 8)
    low_confidence_cycle: bool = False   # v9.4: ignore guessed names when frame-level hand confidence is weak
    hand_gap_floor: float = 0.12         # v9.4: gap below which names are not actionable. In "mean" mode this
                                         # is on the same scale as the per-slot `amb` threshold (0.12).
    amb_margin: float = 0.12            # per-slot margin below which a slot counts ambiguous. 2026-12-09: 8 of
                                        # 16 labelled slots decode CORRECTLY below 0.12, two near zero, so this
                                        # bar may be too strict. v9.7 tests 0.05.
    hand_gap_mode: str = "mean"          # 2026-12-08: "mean" = sum(margins)/playable, "sum" = the old formula.
                                         # The old formula summed four margins, so it fired as a function of how
                                         # many cards were affordable - an elixir gate wearing a perception label.
    # counterpush
    counterpush: bool = False
    support_gap: int = 90               # how far behind an advancing unit the support is placed
    defensive_posture: bool = False      # opt-in: suppress attack modes when a tower is below 75%
    defer_defence_for_push: bool = False  # v7.30: bank for a supported Giant instead of answering one minor threat
    defend_lane_mode: str = "width"       # v7.33: "width" = danger lane (max total bar width per lane),
                                          #        "nearest" = lane of the threat closest to our tower (max y)
    defend_only_when_tower_threatened: bool = False  # campaign: ignore threats that are still far from a tower
    defend_threat_y: int = 760           # with the gate above: threat y >= this counts as threatening a tower
    push_enabled: bool = True            # campaign: off -> every play is a cycle/defence, no win-condition ladder push
    defence_max_cost: int = 4            # never spend a 5+ elixir card (the win condition) on defence
    rush_enabled: bool = False            # attack hard when the opponent is provably out of elixir
    rush_when_their_elixir_below: float = 3.0
    rush_min_elixir: float = 6.0
    rush_target_y: int = 700             # rush lands at the bridge, never at our own back
    spell_lead_px: int = 25               # aim this far past the median enemy unit (they walk toward our tower)
    tower_hp_max: int = 2400              # princess tower HP, for the "how many spells left" count
    fireball_damage: int = 300
    arrows_damage: int = 120
    spell_finish_urgent: bool = False     # late game: hit a low tower even if its bar is not tiny yet
    spell_finish_after: float = 150.0     # match seconds after which finishing counts as urgent
    spell_finish_below_urgent: int = 40
    attack_floor_enabled: bool = False    # push when the bar is full even if we are still defending
    attack_floor_elixir: float = 9.0
    attack_floor_min_elapsed: float = 0.0  # 2026-12-09: the floor fires at t~1.9s in 24 of 25 matches, i.e. every
                                           # match opens with a 9.9-elixir all-in at the bridge and no reserve to
                                           # defend the counter-push. v9.9 gates it out of the opening.
    attack_floor_max_danger: int = 150
    rush_max_threat_width: int = 120     # incoming bar width below which a rush may still go (about 1.5 units)
    combo_over_minor_defence: bool = True  # support a live push instead of answering one small unit
    minor_threat_width: int = 45          # total enemy bar width below which a threat is "minor"
    measured: str = ""                   # ladder record, so a reverted variant states why
    river_y: int = 520                   # y of the river; units above it are across, on their side
    combo_min_elixir: float = 3.0         # elixir needed to reinforce troops already across the river
    support_join_y: int = 700            # furthest back a river-crossing reinforcement may be placed
    counterpush_min_elixir: float = 4.0
    counterpush_unit_y: int = 620        # our unit above this y = it is attacking
    # v4: tower-aware play
    lane_targeting: bool = False         # push the lane whose enemy princess tower is weakest
    tower_bar_full: int = 83             # bar width of an undamaged princess tower
    layered_defence: bool = False        # allow a second defender when the threat is big
    push_needs_support_elixir: bool = False   # Giant push also requires elixir for the card that follows it
    defend_y_min: int = 700              # intercept band on our side (river ~700, towers ~838)
    defend_front_offset: int = 20        # v9.12: +20 = land behind the threat, -60 = intercept in front of it
    defend_y_max: int = 800
    # v5: air handling + tower finisher
    air_aware: bool = False              # choose anti-air defenders for air threats
    spell_finish_below: int = 35         # fire a spell at an enemy tower whose bar is this narrow
    spell_finish_min_elixir: float = 4.0
    layer_min_elixir: float = 7.0
    # v6: cycle-control — the Giant is no longer the plan
    win_condition: str = "giant"          # "giant" (push to win) | "cycle" (chip + defend, push only when ahead)
    giant_only_when_ahead: bool = False   # Giant only when we are already ahead on crowns
    ahead_tower_bar_delta: int = 20       # ...or their weakest tower bar is this much narrower than full
    spell_allow_enemy_side: bool = False  # cast on THEIR side of the river (measured: forward spells win more)
    push_clears: str = "field"            # "field" = no enemy unit anywhere; "our_half" = none threatening us
    defence_enabled: bool = True          # v6.3: the replay-opponent ladder says defending 1-for-1 costs more than it saves
    spells_enabled: bool = True           # v6.3: same for spells when cast on clusters we cannot follow up
    search_cells: bool = False
    cycle_split: bool = False             # v6.9: lane chosen from the weaker tower, depth from the card's cost
    cycle_lanes: tuple = (330, 470)
    cycle_y: int = 900
    cycle_max_y: int = 0                  # v9.11: cap the cycle depth (0 = no cap); 600 = walk to the bridge
    cycle_min_elixir: float = 0.0          # v9.11: defence reserve - do not cycle below this many elixir
    cycle_y_by_cost: dict = None          # {5: bridge, 4: mid, 3: back}
    cycle_y_by_name: dict = None          # per-card screen y, fitted from the replay corpus
    giant_target_y: int = 754             # corpus median for a Giant push (the river)            # v6.4: rules pick the card, the simulator picks the cell
    bridge_push_at: float = 0.0           # with the bar this full and nothing threatening, spend into a push
    bridge_x: tuple = (330, 470)          # the two bridge columns
    bridge_y: int = 690                   # just below the river on our side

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
V40 = Strategy(
    version="4.0.0",
    name="tower-aware",
    notes="v3.0.0 (best record) + lane targeting from enemy princess-tower HP bars (push the weaker lane) "
          "and layered defence when a high-HP threat arrives. Still no card-level identity for enemy troops.",
    giant_min_elixir=7.0,
    giant_max_enemy_units=0,
    giant_target=(400, 900),          # overwritten per-tick by lane targeting
    threat_y=770,
    defend_intercept_dy=40,
    tank_bar_width=28,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=7.5,
    cluster_px=130,
    elixir_reserve=2.0,
    cycle_at=9.5,
    cycle_target=(250, 900),
    counterpush=True,
    counterpush_min_elixir=4.0,
    counterpush_unit_y=620,
    lane_targeting=True,
    tower_bar_full=83,
    layered_defence=True,
    layer_min_elixir=7.0,
)

REGISTRY["3.2"] = V32
V41 = Strategy(
    version="4.1.0",
    name="intercept-ahead",
    notes="v4.0.0 + the fix that mattered: defenders are placed AHEAD of the threat (smaller y, clamped "
          "into the 700-800 intercept band) instead of at threat_y+40, which was dropping them onto our own "
          "princess tower (y~838) too late to block anything.",
    giant_min_elixir=7.0,
    giant_max_enemy_units=0,
    giant_target=(400, 900),
    threat_y=770,
    defend_intercept_dy=-35,
    tank_bar_width=28,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=7.5,
    cluster_px=130,
    elixir_reserve=2.0,
    cycle_at=9.5,
    cycle_target=(250, 900),
    counterpush=True,
    counterpush_min_elixir=4.0,
    counterpush_unit_y=620,
    lane_targeting=True,
    tower_bar_full=83,
    layered_defence=True,
    layer_min_elixir=7.0,
    defend_y_min=700,
    defend_y_max=800,
)

REGISTRY["4.0"] = V40
V50 = Strategy(
    version="5.0.0",
    name="air-aware-finisher",
    notes="v4.1.0 + air detection (a unit that crosses the river away from a bridge is flying) so air "
          "threats get Minions/Firecracker instead of ground-only Knight/Mini P.E.K.K.A, plus a tower "
          "finisher: spell an enemy princess tower whose HP bar has shrunk below 35 px.",
    giant_min_elixir=7.0,
    giant_max_enemy_units=0,
    giant_target=(400, 900),
    threat_y=770,
    defend_intercept_dy=-35,
    tank_bar_width=28,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=7.5,
    cluster_px=130,
    elixir_reserve=2.0,
    cycle_at=9.5,
    cycle_target=(250, 900),
    counterpush=True,
    counterpush_min_elixir=4.0,
    counterpush_unit_y=620,
    lane_targeting=True,
    tower_bar_full=83,
    layered_defence=True,
    layer_min_elixir=7.0,
    defend_y_min=700,
    defend_y_max=800,
    air_aware=True,
    spell_finish_below=35,
    spell_finish_min_elixir=4.0,
)

REGISTRY["4.1"] = V41
REGISTRY["5.0"] = V50

V60 = Strategy(
    version="6.0.0",
    name="cycle-control",
    notes=("The simulator said the Giant is the liability: giving it a working elixir reserve made it "
           "fire 3.3x/match and cost 20-28pp of win rate in 200 paired matches. v6 demotes the win "
           "condition to hypothetical: cycle cheap cards at the back, defend in layers, cast spells "
           "FORWARD (5,000-battle corpus: forward Fireball 53.7-56.0% vs own-half 42.7%), and only "
           "send Giant when already ahead."),
    win_condition="cycle",
    giant_min_elixir=9.5,
    giant_only_when_ahead=True,
    ahead_tower_bar_delta=20,
    giant_max_enemy_units=0,
    giant_target=(330, 900),
    threat_y=770,
    defend_intercept_dy=45,
    tank_bar_width=28,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=7.5,
    cluster_px=130,
    elixir_reserve=2.0,
    cycle_at=9.5,
    cycle_target=(250, 900),
    counterpush=True,
    counterpush_min_elixir=4.0,
    counterpush_unit_y=620,
    lane_targeting=True,
    tower_bar_full=83,
    layered_defence=True,
    layer_min_elixir=7.0,
    defend_y_min=700,
    defend_y_max=800,
    air_aware=True,
    spell_finish_below=35,
    spell_finish_min_elixir=4.0,
    spell_allow_enemy_side=True,
)

REGISTRY["6.0"] = V60

V61 = Strategy(
    version="6.1.0",
    name="onnx-cycle-pressure",
    notes=("v6 + the ONNX unit detector (enemy identity/side, opt-in via CRA_ONNX_UNITS=1) + a push gate that "
           "only waits for OUR half to be clear. v6's gate needed an empty enemy field, which the new "
           "detector almost never reports, so the Giant never came out; measured live, the bot cycled at 10 "
           "elixir and lost 0 crowns."),
    win_condition="cycle",
    giant_min_elixir=8.0,
    giant_max_enemy_units=0,
    push_clears="our_half",
    giant_only_when_ahead=False,
    giant_target=(400, 900),
    threat_y=770,
    defend_intercept_dy=45,
    tank_bar_width=28,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=7.5,
    cluster_px=130,
    elixir_reserve=2.0,
    cycle_at=9.5,
    cycle_target=(250, 900),
    counterpush=True,
    counterpush_min_elixir=4.0,
    counterpush_unit_y=620,
    lane_targeting=True,
    tower_bar_full=83,
    layered_defence=True,
    layer_min_elixir=7.0,
    defend_y_min=700,
    defend_y_max=800,
    air_aware=True,
    spell_finish_below=35,
    spell_finish_min_elixir=4.0,
    spell_allow_enemy_side=True,
)

REGISTRY["6.1"] = V61

V62 = Strategy(
    version="6.2.0",
    name="surplus-pressure",
    notes=("v6.1 + pressure from surplus elixir. Live logs showed the bot sitting at the 10-elixir cap and "
           "cycling into its own back row: ~40% of generated elixir was leaking, and every win came from the "
           "opponent over-committing first. Now, when the bar is full (>=9.0) and nothing is threatening, the "
           "surplus goes to a bridge push in the weaker lane instead of another back-row cycle."),
    win_condition="cycle",
    giant_min_elixir=8.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_only_when_ahead=False,
    giant_target=(400, 900),
    threat_y=770,
    defend_intercept_dy=45,
    tank_bar_width=28,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=7.5,
    cluster_px=130,
    elixir_reserve=2.0,
    cycle_at=9.5,
    cycle_target=(250, 900),
    counterpush=True,
    counterpush_min_elixir=4.0,
    counterpush_unit_y=620,
    lane_targeting=True,
    tower_bar_full=83,
    layered_defence=True,
    layer_min_elixir=7.0,
    defend_y_min=700,
    defend_y_max=800,
    air_aware=True,
    spell_finish_below=35,
    spell_finish_min_elixir=4.0,
    spell_allow_enemy_side=True,
    bridge_push_at=9.0,
)

REGISTRY["6.2"] = V62

V63 = Strategy(
    version="6.3.0",
    name="cycle-only",
    notes=("Evidence-driven simplification: on 60 real human attack sequences (replay-driven opponents in "
           "RoyaleSim) a plain cheapest-card cycle won 66.7% while v5/v6/v6.1/v6.2 scored 40-45%. Cycling "
           "keeps elixir moving and never spends on a defence it cannot follow up. v6.3 disables the defence "
           "and spell rules entirely and cycles the cheapest troop at the back."),
    win_condition="cycle",
    defence_enabled=False,
    spells_enabled=False,
    giant_min_elixir=98.0,
    giant_max_enemy_units=0,
    push_clears="field",
    cycle_at=6.0,
    cycle_target=(250, 900),
    counterpush=False,
    lane_targeting=False,
    layered_defence=False,
    air_aware=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["6.3"] = V63

V64 = Strategy(
    version="6.4.0",
    name="cycle-only+cell-search",
    notes=("v6.3 plus simulator-chosen placement: the rules still pick which card to play, but the target cell "
           "is chosen by rolling each candidate 3 s forward in RoyaleSim (autoplay/cell_planner.py, 38 ms "
           "snapshot build + ~0.5 ms per 60 simulated ticks). 1-ply search with the same scoring beat cycle-only "
           "86.7% vs 66.7% against real replay opponents, so the only change here is *where* the card lands."),
    win_condition="cycle",
    defence_enabled=False,
    spells_enabled=False,
    giant_min_elixir=98.0,
    giant_max_enemy_units=0,
    push_clears="field",
    cycle_at=6.0,
    cycle_target=(250, 900),
    counterpush=False,
    lane_targeting=False,
    layered_defence=False,
    air_aware=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
    search_cells=True,
)
REGISTRY["6.4"] = V64

V65 = Strategy(
    version="6.5.0",
    name="cycle+emergency-defence",
    notes=("v6.3 lost 3 of 12 live matches inside 50 s: with defence disabled, any committed push takes a tower "
           "before the cycle can answer (deploys/min was fine at 6.6 — the match simply ended). v6.5 keeps the "
           "cycle as the plan and re-enables ONE card of defence, gated at elixir_reserve=4.0 so the cycle is "
           "never broken to defend a threat we cannot follow up. Spells stay off."),
    win_condition="cycle",
    defence_enabled=True,
    spells_enabled=False,
    elixir_reserve=4.0,
    air_aware=True,
    giant_min_elixir=98.0,
    giant_max_enemy_units=0,
    push_clears="field",
    cycle_at=6.0,
    cycle_target=(250, 900),
    counterpush=False,
    lane_targeting=False,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["6.5"] = V65





V66 = Strategy(
    version="6.6.0",
    name="paired-cycle",
    notes=("Losses with v6.3 deal exactly 0 tower damage even at 25 deploys: a lone troop cycles into a princess "
           "tower plus whatever defends it and dies before connecting. v6.6 keeps the no-defence cycle but waits "
           "for 8.5 elixir, so each decision sends a pair (two cards ~5 s apart) into the same lane instead of a "
           "single card every 6 elixir. Same plan, more bodies per push."),
    win_condition="cycle",
    defence_enabled=False,
    spells_enabled=False,
    giant_min_elixir=98.0,
    giant_max_enemy_units=0,
    push_clears="field",
    cycle_at=8.5,
    cycle_target=(250, 900),
    counterpush=False,
    lane_targeting=False,
    layered_defence=False,
    air_aware=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["6.6"] = V66

V67 = Strategy(
    version="6.7.0",
    name="fast-cycle",
    notes=("v6.6 (cycle gated at 8.5 elixir) lost 1W-12L and deploys fell to 5.4/min: waiting for a pair starves the "
           "board. Deploy rate is the variable that tracks winning in every series so far (wins 8-12/min, losses "
           "below 6). v6.7 keeps v6.3's plan and back cell but cycles at 5.0 elixir, so the cheap 3-4 cost cards "
           "are never blocked and pressure is continuous."),
    win_condition="cycle",
    defence_enabled=False,
    spells_enabled=False,
    giant_min_elixir=98.0,
    giant_max_enemy_units=0,
    push_clears="field",
    cycle_at=5.0,
    cycle_target=(250, 900),
    counterpush=False,
    lane_targeting=False,
    layered_defence=False,
    air_aware=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["6.7"] = V67

V68 = Strategy(
    version="6.8.0",
    name="cycle-only+cell-search-v2",
    notes=("v6.3 plan, with placement from the fixed search score: 3*(dealt-lost) + 0.15*presence + 0.5*surviving "
           "HP. Offline (60 replay opponents) that score gives 91.7% (55/1/4), 5,495 damage dealt and 2,224 "
           "conceded, against 86.7% / 5,519 / 2,320 without the survivability term. v6.4 failed live because the "
           "score had no survivability and an inverted y axis; both are fixed, so this is the promotion test: "
           "40 live matches against v6.3's 40%."),
    win_condition="cycle",
    defence_enabled=False,
    spells_enabled=False,
    giant_min_elixir=98.0,
    giant_max_enemy_units=0,
    push_clears="field",
    cycle_at=6.0,
    cycle_target=(250, 900),
    counterpush=False,
    lane_targeting=False,
    layered_defence=False,
    air_aware=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
    search_cells=True,
)
REGISTRY["6.8"] = V68

V69 = Strategy(
    version="6.9.0",
    name="role-placement",
    notes=("v6.3's plan, but no more single constant placement: the lane is the one whose tower is weakest "
           "(alternating when both are full), and the depth depends on what is being played — a 5-elixir tank "
           "goes to the bridge, a 4-elixir troop to the middle, the 3-elixir cycle cards stay at the back. "
           "Placement is the only change, so a series against v6.3 isolates it."),
    win_condition="cycle",
    defence_enabled=False,
    spells_enabled=False,
    giant_min_elixir=98.0,
    giant_max_enemy_units=0,
    push_clears="field",
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_split=True,
    cycle_lanes=(330, 470),
    cycle_y=900,
    cycle_y_by_cost={5: 690, 4: 800, 3: 900},
    counterpush=False,
    lane_targeting=True,
    layered_defence=False,
    air_aware=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["6.9"] = V69

V70 = Strategy(
    version="7.0.0",
    name="human-placement",
    notes=("Placement fitted to 332,607 real play_card actions from 5,000 ladder replays (HuggingFace corpus). "
           "In the own frame (y=0 our back wall, y=16 the river, mirrored so both sides are comparable): Giant "
           "median y=14 and Mini P.E.K.K.A 14 - i.e. at the river; Knight 12, Minions 13; Archers and Musketeer 7 "
           "- at the back; spells land on the enemy side (Arrows 21, Fireball 22). Lanes are 50/50. The bot had "
           "one cell for everything, always the left lane. Screen y = 1340 - y_tiles*41.875."),
    win_condition="cycle",
    defence_enabled=False,
    spells_enabled=True,
    giant_min_elixir=98.0,
    giant_max_enemy_units=0,
    push_clears="field",
    cycle_at=6.0,
    cycle_target=(355, 754),
    cycle_split=True,
    cycle_lanes=(330, 470),
    cycle_y=838,
    cycle_y_by_name={"Giant": 754, "Mini P.E.K.K.A": 754, "Knight": 838, "Minions": 796,
                     "Archers": 1047, "Musketeer": 1047, "Fireball": 420, "Arrows": 460},
    counterpush=False,
    lane_targeting=True,
    layered_defence=False,
    air_aware=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.0"] = V70

V71 = Strategy(
    version="7.1.0",
    name="human-placement+defence",
    notes=("v7.0 placement plus defence, which v7.0 never did: every one of its three live matches logged "
           "defends=0 while the opponent pushed, and the corpus shows humans answer a threat in its own lane, on "
           "top of it (median offset dx 0, dy 0). defend_intercept_dy is therefore 0 instead of 45 px. Same deck, "
           "same cycle depth - the only change is that a threat in our half gets a card."),
    win_condition="cycle",
    defence_enabled=True,
    spells_enabled=True,
    elixir_reserve=2.0,
    air_aware=True,
    giant_min_elixir=98.0,
    giant_max_enemy_units=0,
    push_clears="field",
    cycle_at=6.0,
    cycle_target=(355, 754),
    cycle_split=True,
    cycle_lanes=(330, 470),
    cycle_y=838,
    cycle_y_by_name={"Giant": 754, "Mini P.E.K.K.A": 754, "Knight": 838, "Minions": 796,
                     "Archers": 1047, "Musketeer": 1047, "Fireball": 420, "Arrows": 460},
    defend_intercept_dy=0,
    counterpush=False,
    lane_targeting=True,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.1"] = V71

V72 = Strategy(
    version="7.2.0",
    name="hold-and-defend",
    notes=("v7.1 plus elixir discipline: cycle_at 8.0 instead of 6.0, so the bot stops dumping cards at the cap "
           "(the recorded loss cycled Archers four times at 10.0 elixir while the opponent pushed) and keeps "
           "enough in hand to answer the next threat. Defence and corpus placement unchanged."),
    win_condition="cycle",
    defence_enabled=True,
    spells_enabled=True,
    elixir_reserve=2.0,
    air_aware=True,
    giant_min_elixir=98.0,
    giant_max_enemy_units=0,
    push_clears="field",
    cycle_at=8.0,
    cycle_target=(355, 754),
    cycle_split=True,
    cycle_lanes=(330, 470),
    cycle_y=838,
    cycle_y_by_name={"Giant": 754, "Mini P.E.K.K.A": 754, "Knight": 838, "Minions": 796,
                     "Archers": 1047, "Musketeer": 1047, "Fireball": 420, "Arrows": 460},
    defend_intercept_dy=0,
    counterpush=False,
    lane_targeting=True,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.2"] = V72

V73 = Strategy(
    version="7.3.0",
    name="giant-first",
    notes=("Nine v7 matches dealt exactly 0 tower damage. Cause found in the logs: 'cheapest card' cycling "
           "always picks 3-cost Archers, so the deck's only win condition (Giant, 5) was never played. v7.3 "
           "pushes the Giant at 9 elixir when the field is clear, to the river in the weaker lane (corpus median "
           "y=14 -> screen 754), and keeps v7.2's hold-and-defend cycle otherwise."),
    win_condition="cycle",
    defence_enabled=True,
    spells_enabled=True,
    elixir_reserve=2.0,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=0,
    push_clears="field",
    giant_target_y=754,
    cycle_at=8.0,
    cycle_target=(355, 754),
    cycle_split=True,
    cycle_lanes=(330, 470),
    cycle_y=838,
    cycle_y_by_name={"Giant": 754, "Mini P.E.K.K.A": 754, "Knight": 838, "Minions": 796,
                     "Archers": 1047, "Musketeer": 1047, "Fireball": 420, "Arrows": 460},
    defend_intercept_dy=0,
    counterpush=False,
    lane_targeting=True,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.3"] = V73

V75 = Strategy(
    version="7.5.0",
    name="ranged-cycle-reaches-the-river",
    notes=("Same strategy as v7.3 with one placement change. Measured on the frames the bot itself saw: our "
           "units were on the enemy half of the board in 1 of 102 frames (match 1) and 2 of 117 (match 2), and "
           "both matches dealt 0 tower damage. Cause: the cycle placed Archers and Musketeer at y=1047, our own "
           "back line, so they had ~700 px to walk and died on the way - the cycle could never chip. v7.5 keeps "
           "everything else identical (cycle_at 8.0, Giant gate untouched) and moves the two ranged cards to "
           "y=760, just behind the bridge, so a cycle card can actually reach a tower."),
    win_condition="cycle",
    defence_enabled=True,
    spells_enabled=True,
    elixir_reserve=2.0,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=0,
    push_clears="field",
    giant_target_y=754,
    cycle_at=8.0,
    cycle_target=(355, 754),
    cycle_split=True,
    cycle_lanes=(330, 470),
    cycle_y=838,
    cycle_y_by_name={"Giant": 754, "Mini P.E.K.K.A": 754, "Knight": 838, "Minions": 760,
                     "Archers": 760, "Musketeer": 760, "Fireball": 420, "Arrows": 460},
    defend_intercept_dy=0,
    counterpush=False,
    lane_targeting=True,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.5"] = V75

V76 = Strategy(
    version="7.6.0",
    name="giant-enabled-cycle",
    notes=("v6.3's churn, but with the deck's only win condition actually playable. Measured reason: in 12 recent "
           "matches PUSH Giant fired 0 times, every loss dealt exactly 0 tower damage, and two of eight deck slots "
           "(Giant 5, Fireball 4) were never played because the cycle always takes the cheapest card - 34 of 40 "
           "deploys came from one slot in one match. v7.6 keeps cycle_at 6.0, no defence, no spells and the same "
           "cycle placement, but sets giant_min_elixir to 9.0, allows the push when OUR half is clear "
           "(push_clears='our_half', at most one enemy unit) instead of demanding an empty field, and holds elixir "
           "for the Giant instead of dumping it at 6."),
    win_condition="giant",
    hold_for_wincon=True,
    wincon_min_elixir=9.0,
    defence_enabled=False,
    spells_enabled=False,
    elixir_reserve=2.0,
    air_aware=False,
    giant_min_elixir=9.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_target_y=754,
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_y=900,
    defend_intercept_dy=0,
    counterpush=False,
    lane_targeting=True,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.6"] = V76

V78 = Strategy(
    version="7.8.0",
    name="giant-cycle-plus-defence",
    notes=("v7.6 with defence switched on, which is the one thing every measurement points at. Evidence: after "
           "fixing Giant depth (16/16 pushes at the river instead of behind our tower), the 43% idle freeze and "
           "elixir waste (100% of generated elixir spent, 3% leaked), the record was still 1W-4L and 3 of the 4 "
           "losses scored ZERO crowns while conceding 1-3. Every loss logs defends=0 because defence_enabled was "
           "False - not because sensing failed. This variant answers threats in our half with a cheap card and "
           "keeps the Giant push otherwise."),
    win_condition="giant",
    hold_for_wincon=True,
    wincon_min_elixir=9.0,
    defence_enabled=True,
    spells_enabled=False,
    elixir_reserve=1.5,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_target=(400, 754),
    giant_target_y=754,
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_y=900,
    defend_intercept_dy=0,
    defend_y_min=800,
    defend_y_max=1010,
    counterpush=False,
    lane_targeting=True,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.8"] = V78

V79 = Strategy(
    version="7.9.0",
    name="adaptive-modes",
    notes=("Switches mode inside the match instead of running one policy. Research (beatdown and counterpush "
           "guides) plus the project's own logs agree on two things the bot has never done: it never pairs cards "
           "(1 of 271 deploys within 3 s of another) and it sends the tank alone. v7.9 keeps v7.8's defence, adds "
           "SUPPORT behind whatever is already walking, and moves the Giant to our own back (y=950) so support "
           "can join it instead of the Giant arriving at the river alone. Modes, in ladder order: DEFEND a threat "
           "in our half -> SUPPORT an advancing unit -> PUSH the Giant -> CYCLE the cheapest card."),
    win_condition="giant",
    hold_for_wincon=True,
    wincon_min_elixir=9.0,
    defence_enabled=True,
    spells_enabled=False,
    elixir_reserve=1.5,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_target=(400, 950),
    giant_target_y=950,
    counterpush=True,
    counterpush_unit_y=800,
    counterpush_min_elixir=4.0,
    support_gap=90,
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_y=900,
    defend_intercept_dy=0,
    defend_y_min=800,
    defend_y_max=1010,
    lane_targeting=True,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.9"] = V79

V716 = Strategy(
    version="7.16.0",
    name="adaptive-archetype",
    notes=("v7.9 + spells that read the opponent. Jerry's replay: densest cluster 15 units inside 120 px, and the "
           "opponent's pool was a swarm deck (136 skeletons, 132 goblins, 80 minions). No single high-damage card "
           "answers that - Fireball at 4 elixir does. So spells are on, Fireball is preferred on dense clusters "
           "(n>=4) regardless of price, and the cluster radius/thresholds adapt to the archetype the opponent model "
           "infers: swarm widens the radius and lowers the bar, beatdown raises it and keeps elixir home."),
    win_condition="giant",
    hold_for_wincon=True,
    wincon_min_elixir=9.0,
    defence_enabled=True,
    spells_enabled=True,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=4.0,
    spell_allow_enemy_side=True,
    cluster_px=120,
    elixir_reserve=1.5,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_target=(400, 950),
    giant_target_y=950,
    counterpush=True,
    counterpush_unit_y=800,
    counterpush_min_elixir=4.0,
    combo_min_elixir=3.0,
    support_gap=90,
    support_join_y=700,
    river_y=520,
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_y=900,
    defend_intercept_dy=0,
    defend_y_min=800,
    defend_y_max=1010,
    defence_max_cost=4,
    lane_targeting=True,
    layered_defence=False,
    bridge_push_at=0.0,
)
REGISTRY["7.16"] = V716

V717 = Strategy(
    version="7.17.0",
    name="archetype-plus-rush",
    notes=("v7.16 + rush. Jerry: 'if he is out of elixir and we have elixir, spend all and rush - he cannot defend'. "
           "The opponent model already counts what he spent; elixir_now() turns that into an UPPER BOUND on what he "
           "still holds (regen 1/2.8s capped at 10x, minus spend). RUSH fires only when even that optimistic bound is "
           "<= 3 and we hold >= 6, aiming at his weakest tower's lane - and never while a threat is already in our "
           "half, because that is a rush counter-push waiting to happen."),
    win_condition="giant",
    hold_for_wincon=True,
    wincon_min_elixir=9.0,
    defence_enabled=True,
    spells_enabled=True,
    arrows_min_targets=3,
    fireball_min_targets=2,
    fireball_min_elixir=4.0,
    spell_allow_enemy_side=True,
    cluster_px=120,
    rush_enabled=True,
    rush_when_their_elixir_below=3.0,
    rush_min_elixir=6.0,
    elixir_reserve=1.5,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_target=(400, 950),
    giant_target_y=950,
    counterpush=True,
    counterpush_unit_y=800,
    counterpush_min_elixir=4.0,
    combo_min_elixir=3.0,
    support_gap=90,
    support_join_y=700,
    river_y=520,
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_y=900,
    defend_intercept_dy=0,
    defend_y_min=800,
    defend_y_max=1010,
    defence_max_cost=4,
    lane_targeting=True,
    layered_defence=False,
    bridge_push_at=0.0,
)
REGISTRY["7.17"] = V717

V718 = Strategy(
    version="7.18.0",
    name="attack-floor",
    notes=("v7.17 + an attack floor, because blocks 5-12 measured 0-4 pushes against 62-109 defences and won 31%. The "
           "threat-visible-at-600 fix made 'our half is clear' effectively never true, so the Giant was never spent "
           "and every loss scored zero crowns. When the bar reaches 9 elixir and the incoming force is under 150 px "
           "of bar width, the bot now pushes anyway - full elixir spent on defence is elixir spent on nothing."),
    win_condition="giant", hold_for_wincon=True, wincon_min_elixir=9.0,
    defence_enabled=True, spells_enabled=True, arrows_min_targets=3, fireball_min_targets=2,
    fireball_min_elixir=4.0, spell_allow_enemy_side=True, cluster_px=120,
    rush_enabled=True, rush_when_their_elixir_below=3.0, rush_min_elixir=6.0,
    attack_floor_enabled=True, attack_floor_elixir=9.0, attack_floor_max_danger=150,
    elixir_reserve=1.5, air_aware=True, giant_min_elixir=9.0, giant_max_enemy_units=1,
    push_clears="our_half", giant_target=(400, 950), giant_target_y=950,
    counterpush=True, counterpush_unit_y=800, counterpush_min_elixir=4.0, combo_min_elixir=3.0,
    support_gap=90, support_join_y=700, river_y=520,
    cycle_at=6.0, cycle_target=(250, 900), cycle_y=900,
    defend_intercept_dy=0, defend_y_min=800, defend_y_max=1010, defence_max_cost=4,
    lane_targeting=True, layered_defence=False, bridge_push_at=0.0,
)
REGISTRY["7.18"] = V718

V719 = Strategy(
    version="7.19.0",
    name="spell-aim-and-finish",
    notes=("v7.18 + the two things Jerry saw in his replay: spells aimed at the CENTROID could land in the gap "
           "between units (they now aim at the median MEMBER plus a 25 px lead, because troops walk toward our "
           "tower), and nothing counted how many spells a dying tower still needs. Bar width is proportional to "
           "remaining HP, so the FINISH branch now reports 'needs~N' and engages URGENT late in the match when a "
           "tower is under 40 px even if it is not yet tiny."),
    win_condition="giant", hold_for_wincon=True, wincon_min_elixir=9.0,
    defence_enabled=True, spells_enabled=True, arrows_min_targets=3, fireball_min_targets=2,
    fireball_min_elixir=4.0, spell_allow_enemy_side=True, cluster_px=120,
    spell_lead_px=25, tower_hp_max=2400, fireball_damage=300, arrows_damage=120,
    spell_finish_below=20, spell_finish_min_elixir=4.0,
    spell_finish_urgent=True, spell_finish_after=150.0, spell_finish_below_urgent=40,
    rush_enabled=True, rush_when_their_elixir_below=3.0, rush_min_elixir=6.0, rush_target_y=700,
    attack_floor_enabled=True, attack_floor_elixir=9.0, attack_floor_max_danger=150,
    elixir_reserve=1.5, air_aware=True, giant_min_elixir=9.0, giant_max_enemy_units=1,
    push_clears="our_half", giant_target=(400, 950), giant_target_y=950,
    counterpush=True, counterpush_unit_y=800, counterpush_min_elixir=4.0, combo_min_elixir=3.0,
    support_gap=90, support_join_y=700, river_y=520,
    cycle_at=6.0, cycle_target=(250, 900), cycle_y=900,
    defend_intercept_dy=0, defend_y_min=800, defend_y_max=1010, defence_max_cost=4,
    lane_targeting=True, layered_defence=False, bridge_push_at=0.0,
)
REGISTRY["7.19"] = V719

V710 = Strategy(
    version="7.10.0",
    name="adaptive-plus-defensive-posture",
    defensive_posture=True,
    notes=("v7.9 with one added rule, from its own series: both losses were 3-CROWN losses while the bot was pushing "
           "(one spent 103 elixir attacking and still lost three towers). When a princess tower is already below "
           "75% the attack modes are suppressed - no Giant push, no support - and the bot only defends and cycles, "
           "so it builds before it commits. Healthy towers behave exactly like v7.9."),
    win_condition="giant",
    hold_for_wincon=True,
    wincon_min_elixir=9.0,
    defence_enabled=True,
    spells_enabled=False,
    elixir_reserve=1.5,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_target=(400, 950),
    giant_target_y=950,
    counterpush=True,
    counterpush_unit_y=800,
    counterpush_min_elixir=4.0,
    support_gap=90,
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_y=900,
    defend_intercept_dy=0,
    defend_y_min=800,
    defend_y_max=1010,
    lane_targeting=True,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.10"] = V710

V711 = Strategy(
    version="7.11.0",
    name="adaptive-plus-spells",
    notes=("v7.9 with spells switched on, because the only reason they were off was inherited from the v6.3 cycle "
           "baseline and justified by a simulator that cannot gate anything (it models level 11 against an account "
           "at levels 1-3 and produces 0/60 zero-damage matches where live produces 8/13). Replay evidence says the "
           "opponent actually plays swarm decks: the ONNX detector finds 17-20 units on single frames of a recorded "
           "ladder loss (skeletons, goblins, spear goblins, minions, a brawler and a bomber), which is exactly what "
           "Arrows at 3 elixir is for. Fires on >=3 clustered units within 120 px, on either side of the river."),
    win_condition="giant",
    hold_for_wincon=True,
    wincon_min_elixir=9.0,
    defence_enabled=True,
    spells_enabled=True,
    arrows_min_targets=3,
    fireball_min_targets=4,
    spell_allow_enemy_side=True,
    cluster_px=120,
    elixir_reserve=1.5,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_target=(400, 950),
    giant_target_y=950,
    counterpush=True,
    counterpush_unit_y=800,
    counterpush_min_elixir=4.0,
    support_gap=90,
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_y=900,
    defend_intercept_dy=0,
    defend_y_min=800,
    defend_y_max=1010,
    lane_targeting=True,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.11"] = V711

V712 = Strategy(
    version="7.12.0",
    name="adaptive-plus-spells-plus-finish",
    notes=("v7.11 plus finishing kills: Fireball/Arrows straight at an enemy tower whose bar is nearly gone (<=20 px "
           "of the 83 px full bar) once 4 elixir is available, before any other decision. This was unreachable "
           "before: senses threw away enemy towers with w < 40, i.e. every damaged tower, so the finish branch had "
           "nothing to fire at even when spell_finish_below was set. The bar filter is now >=6 px, and the spell is "
           "aimed at the tower's own y instead of a hardcoded 210."),
    win_condition="giant",
    hold_for_wincon=True,
    wincon_min_elixir=9.0,
    defence_enabled=True,
    spells_enabled=True,
    arrows_min_targets=3,
    fireball_min_targets=4,
    spell_allow_enemy_side=True,
    cluster_px=120,
    spell_finish_below=20,
    spell_finish_min_elixir=4.0,
    elixir_reserve=1.5,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_target=(400, 950),
    giant_target_y=950,
    counterpush=True,
    counterpush_unit_y=800,
    counterpush_min_elixir=4.0,
    support_gap=90,
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_y=900,
    defend_intercept_dy=0,
    defend_y_min=800,
    defend_y_max=1010,
    lane_targeting=True,
    layered_defence=False,
    bridge_push_at=0.0,
)
REGISTRY["7.12"] = V712

V713 = Strategy(
    version="7.13.0",
    name="combo-when-across",
    measured="1W-5L over 6 ladder matches",
    notes=("v7.12 plus grouping: when troops of ours are already across the river, reinforcing them outranks "
           "everything except finishing a tower and answering a threat, at 3 elixir instead of 4. The bug this "
           "fixes is geometric - the support target was clamped to y >= 700 (our own half), so a card meant to help "
           "a unit standing at y=430 landed 270 px behind it, arrived late and fought alone. Cross-river "
           "reinforcements now land at the river's edge (y ~ 480-700) and walk into the fight."),
    win_condition="giant",
    hold_for_wincon=True,
    wincon_min_elixir=9.0,
    defence_enabled=True,
    spells_enabled=True,
    arrows_min_targets=3,
    fireball_min_targets=4,
    spell_allow_enemy_side=True,
    cluster_px=120,
    spell_finish_below=20,
    spell_finish_min_elixir=4.0,
    elixir_reserve=1.5,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_target=(400, 950),
    giant_target_y=950,
    counterpush=True,
    counterpush_unit_y=800,
    counterpush_min_elixir=4.0,
    combo_min_elixir=3.0,
    support_gap=90,
    support_join_y=700,
    river_y=520,
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_y=900,
    defend_intercept_dy=0,
    defend_y_min=800,
    defend_y_max=1010,
    lane_targeting=True,
    layered_defence=False,
    bridge_push_at=0.0,
)
REGISTRY["7.13"] = V713

V714 = Strategy(
    version="7.14.0",
    name="combo-with-real-tower-bars",
    measured="0W-6L over 6 ladder matches",
    notes=("v7.13 with the tower detector fixed. v7.13's six-match series was 1W-5L even though every new behaviour "
           "fired (SPELL 1-3, COMBO 0-3, FINISH 1-4 per match), and match 4 fired four FINISH spells and scored zero "
           "crowns. Cause: the enemy-tower detector reported FOUR bars on a board with three - (556,165,33), "
           "(612,184,88), (215,188,83), (595,252,37) on one recorded frame - including an 88 px bar against an 83 px "
           "full-health reference. FINISH was aiming at phantom wounded towers. Bars are now held to <= 1.1x full "
           "and detections within 70 px are merged, which leaves the two real princess towers."),
    win_condition="giant",
    hold_for_wincon=True,
    wincon_min_elixir=9.0,
    defence_enabled=True,
    spells_enabled=True,
    arrows_min_targets=3,
    fireball_min_targets=4,
    spell_allow_enemy_side=True,
    cluster_px=120,
    spell_finish_below=20,
    spell_finish_min_elixir=4.0,
    elixir_reserve=1.5,
    air_aware=True,
    giant_min_elixir=9.0,
    giant_max_enemy_units=1,
    push_clears="our_half",
    giant_target=(400, 950),
    giant_target_y=950,
    counterpush=True,
    counterpush_unit_y=800,
    counterpush_min_elixir=4.0,
    combo_min_elixir=3.0,
    support_gap=90,
    support_join_y=700,
    river_y=520,
    cycle_at=6.0,
    cycle_target=(250, 900),
    cycle_y=900,
    defend_intercept_dy=0,
    defend_y_min=800,
    defend_y_max=1010,
    lane_targeting=True,
    layered_defence=False,
    bridge_push_at=0.0,
)
REGISTRY["7.14"] = V714

V74 = Strategy(
    version="7.4.0",
    name="giant-race-no-defence",
    notes=("v7.3 with defence switched OFF. In the v7.3 runs defence swallowed 19-24 of 21-27 deploys and four "
           "straight matches dealt 0 damage: every elixir went into answering pushes that our level-1-3 troops "
           "lose anyway. v7.4 races instead - Giant at 9 elixir, cycle at 8, corpus placement, no defence. This "
           "isolates defence as the variable, since v6.3 (also no defence) is still the best live policy at 40%."),
    win_condition="cycle",
    defence_enabled=False,
    spells_enabled=True,
    elixir_reserve=2.0,
    air_aware=False,
    giant_min_elixir=9.0,
    giant_max_enemy_units=0,
    push_clears="field",
    giant_target=(400, 754),
    giant_target_y=754,
    cycle_at=8.0,
    cycle_target=(355, 754),
    cycle_split=True,
    cycle_lanes=(330, 470),
    cycle_y=838,
    cycle_y_by_name={"Giant": 754, "Mini P.E.K.K.A": 754, "Knight": 838, "Minions": 796,
                     "Archers": 1047, "Musketeer": 1047, "Fireball": 420, "Arrows": 460},
    counterpush=False,
    lane_targeting=True,
    layered_defence=False,
    spell_finish_below=0,
    bridge_push_at=0.0,
)
REGISTRY["7.4"] = V74


def get(version: str) -> Strategy:
    key = version.lstrip("v")
    if key in REGISTRY:
        return REGISTRY[key]
    for s in REGISTRY.values():
        if s.version == key or s.name == key:
            return s
    # "v4" should resolve to the newest 4.x
    minor = [s for s in REGISTRY.values() if s.version.startswith(key + ".")]
    if minor:
        return max(minor, key=lambda s: tuple(int(x) for x in s.version.split(".")))
    raise KeyError(f"unknown strategy version: {version}")


# --- v7.20: answer a single ground-only melee unit with air, and meet it in front of the tower -------------
V720 = Strategy(
    version="7.20.0",
    name="air-counter",
    notes=("v7.9 + Jerry's report: a single Mini P.E.K.K.A walked in and sat in our half for 182 of 200 frames "
           "chipping a tower. Two changes: (1) against ground-only melee (Mini P.E.K.K.A, Prince, Knight, "
           "Valkyrie, Giant, Hog, Barbarians, skeletons, goblins) the engine now answers with Minions - air, "
           "immune to them, and out-damages them; (2) the defender is placed 50 px TOWARD our tower from the "
           "threat, so it body-blocks on the approach instead of spawning under a unit already at the tower."),
    defence_enabled=True,
    air_aware=True,
    elixir_reserve=1.5,
    defend_intercept_dy=50,        # land in front of the threat, on the tower side
    defend_y_min=780,
    defend_y_max=1060,
    spells_enabled=True,
    spell_finish_below=20,
    spell_finish_min_elixir=4,
    fireball_min_elixir=4.0,
)
REGISTRY["7.20"] = V720


# --- v7.21: v7.9 exactly, plus the defence fixes. v7.20 was a trap -------------------------------
# v7.20 was constructed as a fresh Strategy(), so every field I did not name quietly took the CLASS DEFAULTS
# rather than v7.9's values: cycle_at 9.5 instead of 6.0, giant_min_elixir 8.0 instead of 9.0, giant_target
# y=940 instead of 950. Block 29 (1W-4L) therefore tested "v7.9 + defence fix" only in name. v7.21 clones
# v7.9 attribute-for-attribute and then changes ONLY the defence targeting.
V721 = Strategy(**{k: v for k, v in vars(REGISTRY["7.9"]).items() if not k.startswith("_")})
V721.version = "7.21.0"
V721.name = "v79-defence-fixed"
V721.notes = ("v7.9 (adaptive-modes) with nothing changed except the three defence defects Jerry's replay exposed: "
              "(1) defenders land BETWEEN the threat and our tower instead of behind it [floor threat.y+20, window "
              "780-1060, intercept +50]; (2) ground-only melee (Mini P.E.K.K.A/Prince/Knight/Valkyrie/Giant/Hog) is "
              "answered with Minions, which they cannot hit; (3) every other v7.9 number is preserved exactly, so a "
              "result change is attributable to the defence fix and not to silently inherited defaults.")
V721.defend_intercept_dy = 50
V721.defend_y_min = 780
V721.defend_y_max = 1060
REGISTRY["7.21"] = V721


# --- v7.22: only push the Giant with support behind it -----------------------------------------------
V722 = Strategy(**{k: v for k, v in vars(REGISTRY["7.21"]).items() if not k.startswith("_")})
V722.version = "7.22.0"
V722.name = "push-with-support"
V722.notes = ("v7.21 + a conversion gate. Across 29 v7.21 games, 12 of 17 losses scored ZERO crowns while deploys "
              "per game were identical in wins and losses (median 40.5 vs 37.0), so the problem is not over-committing "
              "but failing to convert: the log shows a Giant pushed at 7.58 elixir in 3x overtime, leaving 2.5 elixir "
              "behind it, so no support card ever arrived and it died alone. A Giant push now also requires ~2.5 "
              "elixir left for the follow-up card unless none is in hand.")
V722.push_needs_support_elixir = True
REGISTRY["7.22"] = V722


# --- v7.23: play from 3 elixir, not 6 ------------------------------------------------------------
# Measured: v7.21 2610 s idle over 29 games, v7.22 1661 s over 18 (about 90 s of doing nothing per game), plus
# losses at 5, 11, 12 and 21 deploys. cycle_at was 6.0, so outside the 20 s opening the bot refused to touch a
# card until the bar had SIX elixir. At 2.8 s per elixir, every defence that spent down to 4-5 bought it 3-6 s of
# standing still, and a defended push that cost 10 elixir parked it entirely. A human plays from 3 - the cost of
# the cheapest card in hand.
V723 = Strategy(**{k: v for k, v in vars(REGISTRY["7.22"]).items() if not k.startswith("_")})
V723.version = "7.23.0"
V723.name = "play-from-three"
V723.notes = ("v7.22 + cycle_at 6.0 -> 3.0. Idle time was ~90 s per game and blocks produced 5-, 11-, 12- and 21-deploy "
              "matches because the bot would not play a card below six elixir after the 20 s opening. It now plays "
              "whenever the cheapest card in hand is affordable, subject to the 1.5 reserve and the 4 s win-condition hold.")
V723.cycle_at = 3.0
REGISTRY["7.23"] = V723


# --- v7.24: cycle is not a mono-repeat ------------------------------------------------------------
# v7.23 fixed the ~90 s of idle by lowering cycle_at to 3.0, but a 3-cost Minions is affordable at exactly 3
# elixir, so the gate never closed: block 40 logged 45 deploys in a single loss, "elixir: spent 16 vs generated 8
# (192%)", and the same back-corner Minions was replayed every 3-4 s while the opponent walked a tank in. The
# engine now floors the threshold at (card cost + 0.5) so a doubled bar cannot undercut the card, prefers a card
# other than the one just cycled, and refuses to cycle twice inside cycle_min_gap.
V724 = Strategy(**{k: v for k, v in vars(REGISTRY["7.23"]).items() if not k.startswith("_")})
V724.version = "7.24.0"
V724.name = "no-mono-cycle"
V724.notes = ("v7.23 + cycle_at 3.0 -> 6.0, a 2.5 s cycle gap, a card floor of cost+0.5 and a no-repeat rule. "
              "v7.23's 3.0 gate never closed because the cheapest card costs exactly 3: 45 deploys in one loss and "
              "192% of generated elixir spent. Cycling still fires, but from six and never twice with the same card.")
V724.cycle_at = 6.0
V724.cycle_min_gap = 2.5
REGISTRY["7.24"] = V724


# --- v7.25: one card per two seconds -------------------------------------------------------------
# v7.24's guard only covered CYCLE; block 41 showed the same Minions replaying through SUPPORT six times in ten
# seconds because the hand reader still saw the spent slot (hand_conf 0.0-0.28). The engine now drops any decision
# that repeats the previous card within same_card_gap, whatever rule produced it.
V725 = Strategy(**{k: v for k, v in vars(REGISTRY["7.24"]).items() if not k.startswith("_")})
V725.version = "7.25.0"
V725.name = "one-card-per-tick"
V725.notes = ("v7.24 + a global same-card guard: no card may be deployed twice inside 2 s, regardless of whether "
              "CYCLE, SUPPORT or COMBO proposed it. Fixes the 6x Minions replay caused by low hand-reader confidence.")
V725.same_card_gap = 2.0
REGISTRY["7.25"] = V725



# --- v7.26: deploy-rate budget ----------------------------------------------------------------
# Block 44: 45 matches, 19W-26L (42 %), and deploys/min of 11.6-17.2 in every series. A human plays ~5. The bot
# spends each card the moment it is affordable, so elixir never banks and nothing survives a defence: the wins are
# 30-45 deploys of chip damage, the losses are 40-50 deploys feeding a counterpush. No threshold change fixes that -
# cycle_at, hold_for_wincon and the push gate all only change WHEN each card leaves the hand, not that every card
# leaves it. This version rations the hand instead: 8 offensive deploys per rolling minute, defence exempt.
V726 = Strategy(**{k: v for k, v in vars(REGISTRY["7.24"]).items() if not k.startswith("_")})
V726.version = "7.26.0"
V726.name = "rate-budget"
V726.notes = ("v7.24 + a rolling 60 s deploy budget: 8 non-defence deploys per minute (a human plays ~5, the bot was "
              "playing 11.6-17.2), 16 defence deploys, cycle_at 7.0 so a banked bar can afford tank + support. "
              "Defence is exempt so a late defend cannot cost tower HP.")
V726.cycle_at = 7.0
V726.cycle_min_gap = 3.0
V726.same_card_gap = 2.0
V726.max_deploys_per_min = 8.0
V726.max_defends_per_min = 16.0
REGISTRY["7.26"] = V726



# --- v8.0: corpus placement + one-crown discipline ------------------------------------------------
# Fitted on 155,706 IL battles (analysis/fit_policy.py). The fit killed the rate hypothesis outright: winners and
# losers play 8.33 vs 8.23 cards/min, the same 4.0 s gap, alone-rate 0.49 both, combo 0.444 vs 0.452, defence lag
# 2.70 vs 2.75 s. Nothing aggregate separates them, which is why v7.23-v7.26 all landed in the same band.
#
# What the corpus does give:
#   * per-card modal placements for winning teams, converted with the measured orientation (team = TOP half);
#   * the 1-crown habit: 58,263 of 83,045 wins (70 %) end 1-0, so the plan is take one tower, then hold it.
# The rate budget is off: it was fitted to a hypothesis the data refuted, and it starved the bot (0W-5L, 50-87 %
# of elixir leaked at cap).
V80 = Strategy(**{k: v for k, v in vars(REGISTRY["7.24"]).items() if not k.startswith("_")})
V80.version = "8.0.0"
V80.name = "corpus-placement-one-crown"
V80.notes = ("v7.24 + corpus placements for PUSH/CYCLE and one-crown discipline: once an enemy tower is down the bot "
             "stops pushing and defends. Rate cap removed - the 155k fit showed winners and losers play at the same "
             "8.3 cards/min, so tempo was never the discriminator.")
V80.cycle_at = 5.0
V80.cycle_min_gap = 2.5
V80.same_card_gap = 2.0
V80.max_deploys_per_min = 0.0
V80.use_corpus_placement = True
V80.one_crown_hold = True
REGISTRY["8.0"] = V80



# --- v9.0: card-cycle memory ---------------------------------------------------------------------
# Every log this session shows the bot replaying one card far faster than an 8-card deck allows: "SUPPORT Archers"
# eight times in 30 s, "DEFEND Minions" five times in 20 s, "SUPPORT Minions" six times in 10 s. The hand reader
# reports hand_conf 0.0-0.28, so a spent slot keeps reading as available. Four other cards must be played before a
# card returns; enforcing that is a correctness fix, not a tuning knob.
#
# Also drops the one-crown hold (v8.0 measured 1W-5L: handing over tempo after one tower loses more than it saves)
# and keeps the corpus placements for PUSH/CYCLE, which are the one part of the fit with real evidence behind them.
V90 = Strategy(**{k: v for k, v in vars(REGISTRY["8.0"]).items() if not k.startswith("_")})
V90.version = "9.0.0"
V90.name = "card-cycle-memory"
V90.notes = ("v8.0 with the one-crown hold removed and a 4-card cycle memory added: a card cannot be replayed until "
             "four other cards have been played. The bot had been replaying one card 6-8x in ten seconds because the "
             "hand reader cannot see a spent slot. Corpus placements stay; the rate cap stays off.")
V90.cycle_at = 5.0
V90.cycle_min_gap = 2.5
V90.same_card_gap = 2.0
V90.max_deploys_per_min = 0.0
V90.use_corpus_placement = True
V90.one_crown_hold = False
V90.cycle_memory = 4
REGISTRY["9.0"] = V90



# --- v9.1: cycle memory OFF after it measured as a regression ------------------------------------
# CORRECTION (after the fact): the 4W-38L that this version was built on is CONFOUNDED. Those 42 matches ran on a
# build where _LAST (the v7.24 cycle gap) was never reset between matches, so from match 2 onwards the CYCLE rule
# compared this match's clock against the previous match's and returned None every tick. Deploys fell to 4-14 and
# the bot stopped defending - the exact signature attributed here to the card-cycle memory.
#
# With that bug fixed, v9.0 (memory ON) was re-run: deploys 10-51 per match, no starvation, 4W-6L. So the memory is
# not the cause of the collapse. It is also not proven to help: that is a 10-match sample against ~40 % baseline.
#
# The flag therefore stays at 0 as the conservative default - NOT because the memory was shown to hurt. An A/B with
# the clock fix in place is the honest way to settle it.
V91 = Strategy(**{k: v for k, v in vars(REGISTRY["9.0"]).items() if not k.startswith("_")})
V91.version = "9.1.0"
V91.name = "cycle-memory-off"
V91.notes = ("v9.0 with cycle_memory=0. The memory measured as a regression (4W-38L, deploys 4-14 per full match): "
             "with a stale hand reader, denying the last four cards leaves the bot unable to defend. Keeps corpus "
             "placements and the perception fixes; the memory waits for a hand reader that tracks the real cycle.")
V91.cycle_memory = 0
REGISTRY["9.1"] = V91



# --- v9.3: spells actually enabled ----------------------------------------------------------------
# spells_enabled was flipped off at v7.21 and stayed off through 8.0, 9.0 and 9.1 - the builds that actually shipped
# recent ladder sessions. (It had been on for 7.0-7.5 and 7.11-7.20, so "never used" is too strong: it was used in
# those blocks and then silently disabled.) Nothing records the reason for the 7.21 change, and the effect was
# measurable: across recent runs Fireball left the hand 70+ times and EVERY one was a CYCLE call thrown at the enemy
# side with no target - the spell rules (cluster, tower finish) never ran at all. So the deck's only spell was, in
# practice, a 4-elixir cycle card.
#
# v9.3 turns the spell rules back on and keeps the cycle guard that stops a spell being used as a cheap dump. The
# spell rules have their own gates - fireball_min_elixir 8.0 (so the reserve survives the defence that follows),
# fireball_min_targets 2, cluster_px 120 - so this is not an invitation to spam spells at nothing.
V93 = Strategy(**{k: v for k, v in vars(REGISTRY["9.1"]).items() if not k.startswith("_")})
V93.version = "9.3.0"
V93.name = "spells-on"
V93.notes = ("v9.1 + spells_enabled=True. Spells had been off since v6.3, which meant the only spell in the deck was "
             "being spent as a cycle card. Now Fireball fires on a measured cluster (>=2 targets within 120 px) or to "
             "finish a tower, and only with 8+ elixir; CYCLE can never pick a spell.")
V93.spells_enabled = True
REGISTRY["9.3"] = V93


# --- v9.4: low-confidence frames use slot cycling, not guessed identities ---------------------------------
# Ten live matches on v9.3 produced only 22.7 confirmed deploys against 57.2 decision attempts. The worst
# match completed 8 deploys from 64 attempts and leaked 46% of generated elixir at cap. The repeated failure
# was not the card policy: the hand decoder emitted low-confidence unique assignments, then SUPPORT/DEFEND
# treated those guesses as stable identities and reused stale slots.
V94 = Strategy(**{k: v for k, v in vars(REGISTRY["9.3"]).items() if not k.startswith("_")})
V94.version = "9.4.0"
V94.name = "low-confidence-slot-cycle"
V94.notes = (
    "v9.3 + a frame-level low-confidence fallback. When the hand assignment gap is below 0.12 (mean per "
    "playable slot; it was a sum of four margins until 2026-12-08) or every playable slot is ambiguous, "
    "name-dependent modes are skipped and the bot cycles an affordable ready slot with rotation."
)
V94.low_confidence_cycle = True
V94.hand_gap_floor = 0.12   # mean scale: same bar as the per-slot amb threshold
REGISTRY["9.4"] = V94



# --- v9.5: the SUPPORT-off arm of the strategy experiment ------------------------------------------
# Measured on the 10-match hand-fix block (perception now trustworthy, so this is a real behaviour
# measurement, not an artifact): SUPPORT fired 105 times against DEFEND 63. SUPPORT places troops behind our
# own line at y=700 - it neither defends the tower nor pressures theirs, and it spends elixir the defence
# needs. v9.5 is otherwise identical to v9.4 so the comparison isolates that one rule.
V95 = Strategy(**{k: v for k, v in vars(REGISTRY["9.4"]).items() if not k.startswith("_")})
V95.version = "9.5.0"
V95.name = "no-support"
V95.notes = ("v9.4 with counterpush off: SUPPORT/counterpush disabled, so DEFEND and PUSH/CYCLE take the elixir. "
             "Experiment arm only - measured head-to-head against v9.4, not a promoted default.")
V95.counterpush = False
REGISTRY["9.5"] = V95


# --- v9.6: spend a full bar instead of holding it ----------------------------------------------------------
# Two blocks of live data (48 + 12 matches) split by tower damage:
#   wins : deploys 28.3, defends 5.8  (deploy:defend 4.87)
#   losses: deploys 24.4, defends 8.1  (deploy:defend 3.00)
# Losses take 14% fewer deploys and 40% more defends, and the most common loss is 0-1 towers - a single-tower
# game lost while the bar sat full. `attack_floor` already exists for exactly this ("elixir turning into
# nothing") but is dead code in v9.4: ATTACK-FLOOR fired 0 times in 48 matches. Enable it at >=9 elixir with
# danger below a full second push (150).
#
# CONFOUND, stated up front: defending more may be a *consequence* of losing rather than a cause - a bot that is
# behind is pushed at more. This block tests the causal direction by spending elixir we would otherwise hold; if
# the win rate does not move, the correlation was reverse causality and this arm gets reverted like block 47.
V96 = Strategy(**{k: v for k, v in vars(REGISTRY["9.4"]).items() if not k.startswith("_")})
V96.version = "9.6.0"
V96.name = "attack-floor"
V96.notes = ("v9.4 + attack_floor_enabled. Wins deploy 28.3/defend 5.8, losses 24.4/8.1, and the modal loss is "
             "0-1 towers with the bar full. Pushes at >=9 elixir when incoming danger is below a second push.")
V96.attack_floor_enabled = True
V96.attack_floor_elixir = 9.0
V96.attack_floor_max_danger = 150
REGISTRY["9.6"] = V96


# --- v9.7: loosen the per-slot ambiguity bar ---------------------------------
# On the 16 labelled slots, 8 correct decodes have margin < 0.12 (two at 0.009 and -0.008). The gate was
# treating readable hands as unreadable and falling back to blind slot cycling. v9.7 halves the bar to 0.05 and
# keeps everything else identical so the block compares like with like. If the win rate does not move, the
# conservative bar was not costing anything and this reverts.
V97 = Strategy(**{k: v for k, v in vars(REGISTRY["9.6"]).items() if not k.startswith("_")})
V97.version = "9.7.0"
V97.name = "loose-amb"
V97.notes = ("v9.6 + amb_margin 0.05 (was 0.12). 8/16 labelled slots decode correctly below the old bar, so the "
             "gate was discarding good reads. Everything else identical for a clean comparison.")
V97.amb_margin = 0.05
REGISTRY["9.7"] = V97


# --- v9.8: attack branches were deploying at our own back -----------------------------------------------
# Measured over 1,991 deploys in one block: 93% landed on OUR half, and the attack branches worst of all -
# ATTACK-FLOOR 87 deploys at median y=950, PUSH 15 at y=781, against river_y=520. y=950 is behind our own towers,
# so the win condition was spawned at the back of our half and had to walk the whole arena before it could touch
# anything. That is why blocks spend 109-116% of generated elixir and still lose 0-1 towers.
# Deploy at the bridge instead: on our side of the river, but close enough to cross immediately.
V98 = Strategy(**{k: v for k, v in vars(REGISTRY["9.6"]).items() if not k.startswith("_")})
V98.version = "9.8.0"
V98.name = "bridge-target"
V98.notes = ("v9.6 + giant_target_y 950 -> 560 (just our side of river_y=520). 93% of deploys were landing on our "
             "own half and ATTACK-FLOOR median was y=950, behind our towers; the win condition never crossed.")
V98.giant_target = (400, 560)
V98.giant_target_y = 560
REGISTRY["9.8"] = V98


# --- v9.9: do not open every match with an all-in ------------------------------------------------
# Measured over 25 matches of v9.8: ATTACK-FLOOR fired at a median t=1.9s with 9.9 elixir in 24 of them. The bot's
# first action every single game was to dump its whole bar on a bridge push, leaving 0-2 elixir against the
# counter-push. Matches where the opponent answers immediately lose a tower early and never recover the tempo.
# v9.9 keeps the floor but requires 25s of match time, so the opening is spent on defence and the push is a
# decision rather than a reflex.
V99 = Strategy(**{k: v for k, v in vars(REGISTRY["9.8"]).items() if not k.startswith("_")})
V99.version = "9.9.0"
V99.name = "no-opener-allin"
V99.notes = ("v9.8 + attack_floor_min_elapsed=25. ATTACK-FLOOR fired at t~1.9s with 9.9 elixir in 24/25 matches, "
             "so every game opened with an all-in and nothing left to defend the counter.")
V99.attack_floor_min_elapsed = 25.0
REGISTRY["9.9"] = V99


# --- v9.10: SUPPORT follows the lead unit --------------------------------------------------------
# The 2026-12-10 block fired SUPPORT 333 times and every target was y=700: the fallback branch was a constant,
# so the card landed 80-180 px behind the unit it was meant to help and arrived after the tank had died. A local
# VLM reading 8 loss clips independently reported the same thing ("attacks arrive alone"), and COMBO - the only
# rule that joins a push - fired 10x less often than SUPPORT.
V910 = Strategy(**{k: v for k, v in vars(REGISTRY["9.9"]).items() if not k.startswith("_")})
V910.version = "9.10.0"
V910.name = "support-follows-lead"
V910.notes = ("v9.9 + SUPPORT lands behind the lead unit (min(join_y, lead_y+gap)) instead of a constant y=700. "
              "333/333 SUPPORT targets in the 2026-12-10 block were y=700.")
REGISTRY["9.10"] = V910


# --- v9.11: cycle at the bridge, and keep a defence reserve --------------------------------------
# Two changes the 2026-12-10 data supports, run together at Jerry's request:
#   B. CYCLE at y=781 (248 deploys/block) neither defends nor pressures - cap the depth at 600 so the card walks
#      to the bridge and forces an answer.
#   C. The bot spent 112-125% of generated elixir, so a defence was never affordable when a threat appeared.
#      Raise the cycle floor to 5.0 so one card is always in hand and paid for.
# Bundled deliberately: the user asked for both in one block, which means the result cannot attribute which one
# moved the rate. Deploy rate and idle seconds are the guard rails - banking has caused 40 s idles before.
V911 = Strategy(**{k: v for k, v in vars(REGISTRY["9.10"]).items() if not k.startswith("_")})
V911.version = "9.11.0"
V911.name = "cycle-bridge-reserve"
V911.notes = ("v9.10 + cycle_max_y=600 (was 781) + cycle_min_elixir=5.0. Bundled test of suggestions B and C from "
              "docs/REVIEW-2026-12-10-vlm-losses.md; the block cannot attribute which change helped.")
V911.cycle_max_y = 600
V911.cycle_min_elixir = 5.0
REGISTRY["9.11"] = V911


# --- v9.12: intercept the push instead of trailing it -------------------------------------------
# Log median DEFEND y was 845 while the threats being answered sat around 805: the defender landed BETWEEN the
# push and our tower, i.e. it only engages once the push is already at the tower. The live VLM saw the same thing
# in 10 of 10 loss clips ("no player units near the enemy push"). This puts the defender in FRONT of the threat
# so it meets the push mid-half. Detection threshold (OUR_HALF_Y=700) is deliberately NOT touched: this changes
# where the defender lands, not how often the bot defends.
V912 = Strategy(**{k: v for k, v in vars(REGISTRY["9.11"]).items() if not k.startswith("_")})
V912.version = "9.12.0"
V912.name = "intercept-in-front"
V912.notes = ("v9.11 + defend_intercept_dy=-70, defend_front_offset=-70, defend_y_min=640: the defender meets the "
              "lead instead of 40px behind it. Median DEFEND y should fall from ~845 to ~750.")
V912.defend_intercept_dy = -70   # the placement itself: 70px in FRONT of the threat (was +50, i.e. behind it)
V912.defend_front_offset = -70    # and the floor must allow it, or the +50 clamp wins
V912.defend_y_min = 640
REGISTRY["9.12"] = V912


# --- v9.13: open the cycle gate earlier (amendment, 2026-12-21) -----------------------------------
# Last-50 on v9.12 fell to 14W-36L (28%, below the 30% rule). The split says the bot is passive in its losses:
# wins median deploys 31 / defends 21.5, losses 14.5 / 9.5. So the cycle gate moves earlier on this one knob
# only - cycle_at 5.0 -> 4.0 and cycle_min_elixir 5.0 -> 4.0 - so a quiet hand starts cycling one elixir sooner
# instead of standing idle at 5. (Pre-registered: accept only at >=55% with CI LB >48% over two blocks.)
V913 = Strategy(**{k: v for k, v in vars(REGISTRY["9.12"]).items() if not k.startswith("_")})
V913.version = "9.13.0"
V913.name = "early-cycle"
V913.notes = ("v9.12 + cycle_at 5.0 -> 4.0 and cycle_min_elixir 5.0 -> 4.0: losses deploy 14.5 vs 31 in wins; "
              "start cycling one elixir earlier instead of idling at 5.")
V913.cycle_at = 4.0
V913.cycle_min_elixir = 4.0
REGISTRY["9.13"] = V913


# --- v9.14: defend-first (revision, 2026-12-22) --------------------------------------------------
# Data: across 2026-12-21/22 ladder logs (580 parsed matches) a tower is lost inside 60 s in 409 of 567
# matches that logged a LOST tower, and the win rate after an early tower loss is 24% vs ~35% overall.
# Losses defend 9.5 times (median) against 21.5 in wins (measured earlier). One knob on the best-tested
# base (v9.12, 130W-208L today): defensive_posture - once a princess tower is below 75% HP, suppress the
# attack modes and answer pushes first, so the tower stops bleeding while we chase the win condition.
V914 = Strategy(**{k: v for k, v in vars(REGISTRY["9.12"]).items() if not k.startswith("_")})
V914.version = "9.14.0"
V914.name = "defend-first"
V914.notes = ("v9.12 + defensive_posture=True: a tower below 75% HP suppresses attack modes and defends "
              "first. Evidence: 409/567 matches lose a tower inside 60 s; win rate after that 24%.")
V914.defensive_posture = True
REGISTRY["9.14"] = V914


# --- v7.27: defend-in-front (Arm A, 2026-12-23) ---------------------------------------------------
# Data: v7.23 at 1300-1400 = 151W-214L (41.4%, n=365). Every DEFEND deploy lands behind the threat:
# 8,526 deploys, y median 944, 0% below y=700 (v7.23 defend_y_min 780 / intercept_dy +50 / front_offset +20
# -> target = threat.y + 50 floored at 780). Losses lose their first tower at median 39 s vs 48 s in wins.
# Arm A isolates the defence geometry on v7.23: target = threat.y - 50 clamped at 640, i.e. the defender
# lands IN FRONT of the threat and engages before the tower is hit. Nothing else changes (v9.12 bundled 12
# fields; this is 3 geometry fields on the best-measured base).
V727 = Strategy(**{k: v for k, v in vars(REGISTRY["7.23"]).items() if not k.startswith("_")})
V727.version = "7.27.0"
V727.name = "defend-in-front"
V727.notes = ("v7.23 + defence geometry: defend_y_min 780->640, defend_intercept_dy 50->-50, "
              "defend_front_offset 20->-50. Defenders land in front of the threat (y median was 944, 0% <700).")
V727.defend_y_min = 640
V727.defend_intercept_dy = -50
V727.defend_front_offset = -50
REGISTRY["7.27"] = V727


# --- v7.28: defence-reserve (Arm B, 2026-12-24) -------------------------------------------------
# Arm A (v7.27 defend-in-front) reached n=206: 88W-118L (42.7%) vs v7.23 base 41.4% - a null read,
# promoted/stopped never triggered. Arm B is the second proposal: keep one field, cycle_min_elixir
# 0.0 -> 4.0, so the bot stops spending its bar on cheap cycles (cycle_at 3.0) while a push is inbound
# and has elixir left for the next DEFEND.
V728 = Strategy(**{k: v for k, v in vars(REGISTRY["7.23"]).items() if not k.startswith("_")})
V728.version = "7.28.0"
V728.name = "defence-reserve"
V728.notes = ("v7.23 + cycle_min_elixir 0.0->4.0: do not cycle below 4 elixir so a DEFEND is affordable. "
              "Arm B after Arm A (v7.27) scored 42.7% at n=206 vs base 41.4%.")
V728.cycle_min_elixir = 4.0
REGISTRY["7.28"] = V728


# --- v7.29: cycle-at-eight (offence after the opening) ------------------------------------------
# v7.27's 69 PUSH decisions across 206 result-bearing matches all occur at t=1.7-2.3 s; 137 matches
# have no PUSH at all. The engine trace explains it: at 1x elixir the CYCLE threshold is 3.0-5.5,
# while the win-condition hold does not open until wincon_min_elixir - 2.5 = 6.5. The bar is therefore
# spent before the hold is eligible. Even a hold started at 6.5 cannot reach 9.0 in its 4.0 s budget
# (1x regen earns only ~1.4 elixir in 4.0 s). At cycle_at 8.0 the hold starts at 8.0 and reaches 9.0 in
# 2.8 s, allowing the Giant to be played after the opening when no defence takes priority. The opening
# is deliberately unchanged: its lower threshold overrides cycle_at.
#
# This is one field on the live base and an experiment, not a claimed win-rate improvement. Risks:
# fewer non-defence cycles outside the opening, and cycle_at scales with the elixir multiplier, so
# overtime still needs a separate arm. Keep sensing, defence geometry and placements frozen.
V729 = Strategy(**{k: v for k, v in vars(REGISTRY["7.27"]).items() if not k.startswith("_")})
V729.version = "7.29.0"
V729.name = "cycle-at-eight"
V729.notes = ("v7.27 + cycle_at 3.0->8.0: the 1x bar now enters the existing 4 s win-condition hold at "
              "8 elixir and reaches the 9-elixir Giant gate, instead of cycling at 3-5.5 and starving "
              "PUSH after the opening. Opening and defence geometry are unchanged.")
V729.cycle_at = 8.0
REGISTRY["7.29"] = V729


# --- v7.30: defer minor defence for a supported push ---------------------------------------------
# v7.29 kept the 9-elixir push gate and raised cycle_at to 8.0. Across 210 ladder matches it scored
# 85W-125L (40.5%), produced only one PUSH after the opening (at 125.4 s), and spent the rest of
# its defence elixir under DEFEND-first priority. v7.28 remains the best measured base.
#
# v7.30 isolates the priority/elixir conflict on v7.28: when Giant is affordable and in hand, one
# minor threat (total bar width below minor_threat_width) is allowed to wait while the bot banks to
# its normal push gates. At 9 elixir plus a support card, PUSH fires before DEFEND. A major threat,
# two threats, missing Giant, low health posture, or no win condition still goes through the
# ordinary DEFEND branch. This is one boolean field and deliberately does not change cycle_at,
# giant_min_elixir, wincon_min_elixir, defence geometry, or sight.
V730 = Strategy(**{k: v for k, v in vars(REGISTRY["7.28"]).items() if not k.startswith("_")})
V730.version = "7.30.0"
V730.name = "defer-minor-defence"
V730.notes = ("v7.28 + defer_defence_for_push=True: with Giant in hand, hold elixir through one "
              "minor threat and fire the normal supported 9-elixir PUSH before DEFEND. Major or "
              "multi-unit threats are still defended.")
V730.defer_defence_for_push = True
REGISTRY["7.30"] = V730


# --- v7.33: defend-nearest-first (lane key) -----------------------------------------------------
# v7.28 is the best measured ladder base. The only lane choice in DEFEND is a per-lane total bar-width
# max (engine.py:420), so a wide cluster on one side outvotes a single unit already at a tower on the
# other. Team-3000 review measured 19.2% of 2,283 DEFEND decisions seeing >=2 threats, 67.9% of those
# targeting x<400 (wrong-lane modal agreement 37.1%, 36/97; 74/201). This arm changes ONE field:
# defend_lane_mode "width" -> "nearest": the lane whose closest threat is nearest our tower (max y).
V733 = Strategy(**{k: v for k, v in vars(REGISTRY["7.28"]).items() if not k.startswith("_")})
V733.version = "7.33.0"
V733.name = "defend-nearest-first"
V733.notes = ("v7.28 + defend_lane_mode='nearest': DEFEND picks the lane of the threat nearest our "
              "tower (max y) instead of the lane with the most total bar width. Targets the 37.1% "
              "wrong-lane modal rate; kill gate = 60 matches, modal-lane agreement must beat 37.1% by "
              ">=10 pp.")
V733.defend_lane_mode = "nearest"
REGISTRY["7.33"] = V733


# --- v10.0: Battle Ram as the win condition ------------------------------------------------------
# The first deck we can actually level: battle-ram-bridge is 6,6,6,6,6,9,6,7 and every one of those cards can be
# upgraded with gold we hold (Cannon 114/100, Battle Ram 26/20, Arrows 16/4, Goblin Hut 65/2), while spear-giant is
# copy-blocked in all eight slots. It needed the PUSH rule to stop assuming a Giant.
V9100 = Strategy(**{k: v for k, v in vars(REGISTRY["9.12"]).items() if not k.startswith("_")})
V9100.version = "10.0.0"
V9100.name = "battle-ram"
V9100.notes = ("v9.12 + wincon_card=Battle Ram, push at 7 elixir with support behind it, bridge depth. Deck "
               "battle-ram-bridge: Ram/Valkyrie/Goblins/Cannon/Musketeer/Archers/Minions/Spear Goblins (avg 6.5).")
V9100.wincon_card = "Battle Ram"
V9100.win_condition = "Battle Ram"
V9100.hold_card = "Battle Ram"
V9100.giant_min_elixir = 7.0
V9100.giant_target_y = 560
V9100.giant_target = (400, 560)
REGISTRY["10.0"] = V9100


# --- v11.0: team B, spawner pressure -------------------------------------------------------------
# Team A (spear-giant) and team B (battle ram) now have separate strategies rather than one tuned for a Giant.
# v11.0 keeps the Ram as the win condition and adds a building on an 18 s clock: Goblin Hut produces troops by
# itself, so the bot is never idle, and the opponent has to choose between answering the hut and the Ram.
V1100 = Strategy(**{k: v for k, v in vars(REGISTRY["10.0"]).items() if not k.startswith("_")})
V1100.version = "11.0.0"
V1100.name = "spawner-pressure"
V1100.notes = ("v10.0 + spawner_card=Goblin Hut on an 18s clock at (330,760). Team B deck: Battle Ram, Valkyrie, "
               "Spear Goblins, Cannon, Goblin Hut, Archers, Minions, Arrows.")
V1100.spawner_card = "Goblin Hut"
V1100.spawner_interval = 18.0
V1100.spawner_target = (330, 760)
REGISTRY["11.0"] = V1100


# --- v13.0: make the win condition reachable at 1x elixir -----------------------------------------
# MEASURED DEFECT (2026-12-18), reproduced offline in tools/push_starvation.py against the shipping
# `decide()`: v9.12 sets cycle_at=5.0 (spend the bar on a cheap card) and giant_min_elixir=9.0 (the win
# condition may only be played at 9.0). The bar therefore never rises above ~5.4 at 1x, so a 9-elixir
# Giant push is UNREACHABLE for almost the whole match.
#
# The live signature matches exactly:
#   * the Giant was played 30 times out of 2,014 deploys (1.5%) across 76 ladder matches;
#   * 46 of those 76 matches made NO win-condition push at all;
#   * of the pushes that did happen, 95% landed in the first 5 seconds - the only window where the
#     bar reads full - so the deck's only win condition is spent in the opening and is then
#     unaffordable for the remaining ~90 s.
# This is the same signature docs/BLOCK-60-VERDICT.md records as "every loss scored zero crowns".
#
# The fix has to bank elixir instead of spending it, and it must not idle: the repo has measured
# idling as fatal (block 37: 407 s idle across six games, games of 5 and 12 deploys). So:
#   * cycle_min_elixir rises to 7.0 - the bot keeps a card in hand for the push but still plays;
#   * wincon_min_elixir drops to 7.0 - the push threshold now sits inside the band the bar can hold;
#   * the hold budget becomes a strategy field (wincon_hold_budget) instead of the hard-coded 4.0 s,
#     so the bank is long enough to climb to the threshold at 1x (7.0 -> 9.0 needs 7.0 s at 1x regen
#     and the old 4.0 s budget always expired first) but is still bounded.
# The conversion gate is untouched: a push still needs the Giant plus an affordable support card,
# because a Giant that walks in alone is the documented v7.22 failure.
V1300 = Strategy(**{k: v for k, v in vars(REGISTRY["9.12"]).items() if not k.startswith("_")})
V1300.version = "13.0.0"
V1300.name = "banked-wincon"
V1300.notes = ("v9.12 with the win condition made reachable: bank elixir (cycle_min_elixir 7.0) instead "
               "of spending it at 5.0, and a push threshold of 7.0 that the bar can actually hold at 1x, "
               "with a bounded 7 s hold budget. Fixes the measured defect where the Giant was played in "
               "1.5% of deploys and 46/76 matches made no win-condition push at all.")
V1300.cycle_min_elixir = 7.0
V1300.wincon_min_elixir = 7.0
V1300.giant_min_elixir = 7.0
V1300.wincon_hold_budget = 7.0
REGISTRY["13.0"] = V1300


# --- v14.0: the v13.0 elixir fix, applied to the Battle Ram deck -----------------------------------
# Same measured defect as v13.0, now on the B deck: v10.0 sets wincon_min_elixir 9.0 with cycle_at 5.0,
# so the bar never rises above ~5.4 at 1x and a Battle Ram push is unreachable (run 32, first block:
# 1 Battle Ram mention, 0 pushes). v14.0 is v10.0 with v13.0's reachable-elixir settings, for the
# battle-ram-live deck order we equipped on 2026-12-18.
V1400 = Strategy(**{k: v for k, v in vars(REGISTRY["10.0"]).items() if not k.startswith("_")})
V1400.version = "14.0.0"
V1400.name = "battle-ram-banked"
V1400.notes = ("v10.0 (Battle Ram win condition) with v13.0's reachable-elixir settings: bank elixir "
               "(cycle_min_elixir 7.0), push threshold 7.0, hold budget 7.0. Deck: battle-ram-live "
               "(Goblins/Archers/Minions/Spear Goblins/Battle Ram/Valkyrie/Cannon/Musketeer).")
V1400.cycle_min_elixir = 7.0
V1400.wincon_min_elixir = 7.0
V1400.giant_min_elixir = 7.0
V1400.wincon_hold_budget = 7.0
REGISTRY["14.0"] = V1400


# --- v15.0: the Battle Ram deck with a 6.5 cycle floor -------------------------------------------
# Offline sweep (tools/push_sweep_bram.py, all 70 four-card hands) of the v10.0 base on the
# battle-ram-live deck: v10.0 as shipped pushes 0 times in a 3-minute 1x match (the support gate
# needs 5 + support - 0.5 and the bar cycles at 5.0), v14.0 (7.0 everywhere) pushes 3 times and lost
# 2W-8L live. Raising only the cycle floor to 6.5 makes the bar reach the support gate: 7 pushes,
# all supported, 19 deploys, 161 s idle. This is that candidate (v10.0 + cycle_at/cycle_min_elixir 6.5).
V1500 = Strategy(**{k: v for k, v in vars(REGISTRY["10.0"]).items() if not k.startswith("_")})
V1500.version = "15.0.0"
V1500.name = "battle-ram-ramp"
V1500.notes = ("v10.0 (Battle Ram win condition) with cycle_at and cycle_min_elixir raised 5.0 -> 6.5, "
               "the offline-sweep candidate that yields 7 supported pushes at 1x (v10.0 as shipped: 0; "
               "v14.0: 3). Deck: battle-ram-live.")
V1500.cycle_at = 6.5
V1500.cycle_min_elixir = 6.5
REGISTRY["15.0"] = V1500


# --- campaign: gold objective, not crowns ------------------------------------------------------
# 混沌試煉 / 每日額外獎勵 scores GOLD (ours vs theirs), with no towers to race and no trophies. The ladder profile
# builds elixir into a win-condition push, which is why the campaign losses read 32-37 deploys and 1,708 vs 1,963 /
# 4,639 vs 14,711 gold. The campaign profile instead keeps a cheap cycle going (low cycle_at, no hold-for-wincon),
# turns the ladder win-condition push and spawner clock OFF, and answers only threats already close enough to a
# princess tower to cost us gold. It is a COPY of whichever ladder version is loaded, so CRA_MODE=ladder never
# changes and the ladder registry entries above stay untouched.
CAMPAIGN_OVERRIDES = {
    "win_condition": "cycle",
    "hold_for_wincon": False,
    "push_enabled": False,
    "counterpush": False,
    "spawner_card": "",
    "spawner_interval": 0.0,
    "attack_floor_enabled": False,
    "bridge_push_at": 0.0,
    "one_crown_hold": False,
    # WAS cycle_at 4.0 + opening 30 s, on the premise that the campaign pays out in gold, so the bot should dump a
    # cheap card at the bridge as often as possible. That premise was retracted (docs/CAMPAIGN-LEARNINGS.md
    # section 3: the result screen shows crowns, not gold; the logged "gold" was a gold-pixel mask). Run 24's
    # trace is the consequence: CYCLE at 4.45 elixir -> Firecracker @(250, 600) over and over, single cards thrown
    # onto the enemy half all match with nothing behind them, and elixir accounting reading "spent 170% of generated".
    # Hold the bar like the ladder profile does and spend on defence/pushes instead; no opening dump.
    # cycle_at 4.0 (the old "gold" profile) -> 0W/7L; 9.0 -> 3W/13L; 10.0 (cap only) -> the bot idles when the dealt
    # hand reads poorly (run 28 match 1: 2 deploys in 136 s on a 2-card deck read). 9.0 is the measured middle.
    "cycle_at": 9.0,
    "cycle_min_gap": 1.0,
    "cycle_min_elixir": 0.0,
    "cycle_max_y": 600,
    "opening_seconds": 0.0,
    # The dealt deck is read from the hand, so per-slot margins are lower than in the ladder's fixed-deck matcher:
    # with the ladder bar (0.12) almost every campaign decision fell through to the LOW-CONF path, which picks the
    # cheapest card by slot - that is why run 23 defended with Miner six times in a row. The relabelled fixture
    # (docs/CAMPAIGN-READER.md) puts margin >=0.05 at 1.00 precision (0.02-0.05: 0.98), so use 0.05 here.
    "amb_margin": 0.05,
    "hand_gap_floor": 0.05,
    "defend_only_when_tower_threatened": True,
    # Evidence (2026-12-15, 14 banner-decided campaign matches): wins defended a median 13 times, losses 6; losses
    # also ended a median 166 s vs 201 s, i.e. towers fell early. 760 waited until the threat was at the tower.
    # 640 defends once a push crosses mid-arena, while 520 or higher in its own half is still cycled past.
    "defend_threat_y": 640,
}


def campaign_profile(version="9.12"):
    """Return a campaign (gold-objective) copy of a ladder strategy. Never mutates the ladder instance."""
    base = get(version)
    s = Strategy(**{k: v for k, v in vars(base).items() if not k.startswith("_")})
    s.version = f"{base.version}-campaign"
    s.name = "campaign-" + base.name
    s.notes = ("campaign (gold objective) copy of " + base.name +
               ": cheap elixir cycle, no ladder win-condition push, defence only for threats near a tower.")
    for k, v in CAMPAIGN_OVERRIDES.items():
        setattr(s, k, v)
    return s


def for_mode(version="9.12", mode="ladder"):
    """Strategy for a mode. ladder (default) returns the ladder registry entry untouched; campaign a gold copy."""
    m = (mode or "ladder").strip().lower()
    if m == "campaign":
        return campaign_profile(version)
    return get(version)


# --- v10.0: Battle Ram as the win condition ------------------------------------------------------
# The first deck we can actually level: battle-ram-bridge is 6,6,6,6,6,9,6,7 and every one of those cards can be
# upgraded with gold we hold (Cannon 114/100, Battle Ram 26/20, Arrows 16/4, Goblin Hut 65/2), while spear-giant is
# copy-blocked in all eight slots. It needed the PUSH rule to stop assuming a Giant.
V9100 = Strategy(**{k: v for k, v in vars(REGISTRY["9.12"]).items() if not k.startswith("_")})
V9100.version = "10.0.0"
V9100.name = "battle-ram"
V9100.notes = ("v9.12 + wincon_card=Battle Ram, push at 7 elixir with support behind it, bridge depth. Deck "
               "battle-ram-bridge: Ram/Valkyrie/Goblins/Cannon/Musketeer/Archers/Minions/Spear Goblins (avg 6.5).")
V9100.wincon_card = "Battle Ram"
V9100.win_condition = "Battle Ram"
V9100.hold_card = "Battle Ram"
V9100.giant_min_elixir = 7.0
V9100.giant_target_y = 560
V9100.giant_target = (400, 560)
REGISTRY["10.0"] = V9100


# --- v11.0: team B, spawner pressure -------------------------------------------------------------
# Team A (spear-giant) and team B (battle ram) now have separate strategies rather than one tuned for a Giant.
# v11.0 keeps the Ram as the win condition and adds a building on an 18 s clock: Goblin Hut produces troops by
# itself, so the bot is never idle, and the opponent has to choose between answering the hut and the Ram.
V1100 = Strategy(**{k: v for k, v in vars(REGISTRY["10.0"]).items() if not k.startswith("_")})
V1100.version = "11.0.0"
V1100.name = "spawner-pressure"
V1100.notes = ("v10.0 + spawner_card=Goblin Hut on an 18s clock at (330,760). Team B deck: Battle Ram, Valkyrie, "
               "Spear Goblins, Cannon, Goblin Hut, Archers, Minions, Arrows.")
V1100.spawner_card = "Goblin Hut"
V1100.spawner_interval = 18.0
V1100.spawner_target = (330, 760)
REGISTRY["11.0"] = V1100


# --- v13.0: make the win condition reachable at 1x elixir -----------------------------------------
# MEASURED DEFECT (2026-12-18), reproduced offline in tools/push_starvation.py against the shipping
# `decide()`: v9.12 sets cycle_at=5.0 (spend the bar on a cheap card) and giant_min_elixir=9.0 (the win
# condition may only be played at 9.0). The bar therefore never rises above ~5.4 at 1x, so a 9-elixir
# Giant push is UNREACHABLE for almost the whole match.
#
# The live signature matches exactly:
#   * the Giant was played 30 times out of 2,014 deploys (1.5%) across 76 ladder matches;
#   * 46 of those 76 matches made NO win-condition push at all;
#   * of the pushes that did happen, 95% landed in the first 5 seconds - the only window where the
#     bar reads full - so the deck's only win condition is spent in the opening and is then
#     unaffordable for the remaining ~90 s.
# This is the same signature docs/BLOCK-60-VERDICT.md records as "every loss scored zero crowns".
#
# The fix has to bank elixir instead of spending it, and it must not idle: the repo has measured
# idling as fatal (block 37: 407 s idle across six games, games of 5 and 12 deploys). So:
#   * cycle_min_elixir rises to 7.0 - the bot keeps a card in hand for the push but still plays;
#   * wincon_min_elixir drops to 7.0 - the push threshold now sits inside the band the bar can hold;
#   * the hold budget becomes a strategy field (wincon_hold_budget) instead of the hard-coded 4.0 s,
#     so the bank is long enough to climb to the threshold at 1x (7.0 -> 9.0 needs 7.0 s at 1x regen
#     and the old 4.0 s budget always expired first) but is still bounded.
# The conversion gate is untouched: a push still needs the Giant plus an affordable support card,
# because a Giant that walks in alone is the documented v7.22 failure.
V1300 = Strategy(**{k: v for k, v in vars(REGISTRY["9.12"]).items() if not k.startswith("_")})
V1300.version = "13.0.0"
V1300.name = "banked-wincon"
V1300.notes = ("v9.12 with the win condition made reachable: bank elixir (cycle_min_elixir 7.0) instead "
               "of spending it at 5.0, and a push threshold of 7.0 that the bar can actually hold at 1x, "
               "with a bounded 7 s hold budget. Fixes the measured defect where the Giant was played in "
               "1.5% of deploys and 46/76 matches made no win-condition push at all.")
V1300.cycle_min_elixir = 7.0
V1300.wincon_min_elixir = 7.0
V1300.giant_min_elixir = 7.0
V1300.wincon_hold_budget = 7.0
REGISTRY["13.0"] = V1300


# --- v14.0: the v13.0 elixir fix, applied to the Battle Ram deck -----------------------------------
# Same measured defect as v13.0, now on the B deck: v10.0 sets wincon_min_elixir 9.0 with cycle_at 5.0,
# so the bar never rises above ~5.4 at 1x and a Battle Ram push is unreachable (run 32, first block:
# 1 Battle Ram mention, 0 pushes). v14.0 is v10.0 with v13.0's reachable-elixir settings, for the
# battle-ram-live deck order we equipped on 2026-12-18.
V1400 = Strategy(**{k: v for k, v in vars(REGISTRY["10.0"]).items() if not k.startswith("_")})
V1400.version = "14.0.0"
V1400.name = "battle-ram-banked"
V1400.notes = ("v10.0 (Battle Ram win condition) with v13.0's reachable-elixir settings: bank elixir "
               "(cycle_min_elixir 7.0), push threshold 7.0, hold budget 7.0. Deck: battle-ram-live "
               "(Goblins/Archers/Minions/Spear Goblins/Battle Ram/Valkyrie/Cannon/Musketeer).")
V1400.cycle_min_elixir = 7.0
V1400.wincon_min_elixir = 7.0
V1400.giant_min_elixir = 7.0
V1400.wincon_hold_budget = 7.0
REGISTRY["14.0"] = V1400


# --- v15.0: the Battle Ram deck with a 6.5 cycle floor -------------------------------------------
# Offline sweep (tools/push_sweep_bram.py, all 70 four-card hands) of the v10.0 base on the
# battle-ram-live deck: v10.0 as shipped pushes 0 times in a 3-minute 1x match (the support gate
# needs 5 + support - 0.5 and the bar cycles at 5.0), v14.0 (7.0 everywhere) pushes 3 times and lost
# 2W-8L live. Raising only the cycle floor to 6.5 makes the bar reach the support gate: 7 pushes,
# all supported, 19 deploys, 161 s idle. This is that candidate (v10.0 + cycle_at/cycle_min_elixir 6.5).
V1500 = Strategy(**{k: v for k, v in vars(REGISTRY["10.0"]).items() if not k.startswith("_")})
V1500.version = "15.0.0"
V1500.name = "battle-ram-ramp"
V1500.notes = ("v10.0 (Battle Ram win condition) with cycle_at and cycle_min_elixir raised 5.0 -> 6.5, "
               "the offline-sweep candidate that yields 7 supported pushes at 1x (v10.0 as shipped: 0; "
               "v14.0: 3). Deck: battle-ram-live.")
V1500.cycle_at = 6.5
V1500.cycle_min_elixir = 6.5
REGISTRY["15.0"] = V1500


# --- campaign: gold objective, not crowns ------------------------------------------------------
# 混沌試煉 / 每日額外獎勵 scores GOLD (ours vs theirs), with no towers to race and no trophies. The ladder profile
# builds elixir into a win-condition push, which is why the campaign losses read 32-37 deploys and 1,708 vs 1,963 /
# 4,639 vs 14,711 gold. The campaign profile instead keeps a cheap cycle going (low cycle_at, no hold-for-wincon),
# turns the ladder win-condition push and spawner clock OFF, and answers only threats already close enough to a
# princess tower to cost us gold. It is a COPY of whichever ladder version is loaded, so CRA_MODE=ladder never
# changes and the ladder registry entries above stay untouched.
CAMPAIGN_OVERRIDES = {
    "win_condition": "cycle",
    "hold_for_wincon": False,
    "push_enabled": False,
    "counterpush": False,
    "spawner_card": "",
    "spawner_interval": 0.0,
    "attack_floor_enabled": False,
    "bridge_push_at": 0.0,
    "one_crown_hold": False,
    # WAS cycle_at 4.0 + opening 30 s, on the premise that the campaign pays out in gold, so the bot should dump a
    # cheap card at the bridge as often as possible. That premise was retracted (docs/CAMPAIGN-LEARNINGS.md
    # section 3: the result screen shows crowns, not gold; the logged "gold" was a gold-pixel mask). Run 24's
    # trace is the consequence: CYCLE at 4.45 elixir -> Firecracker @(250, 600) over and over, single cards thrown
    # onto the enemy half all match with nothing behind them, and elixir accounting reading "spent 170% of generated".
    # Hold the bar like the ladder profile does and spend on defence/pushes instead; no opening dump.
    # cycle_at 4.0 (the old "gold" profile) -> 0W/7L; 9.0 -> 3W/13L; 10.0 (cap only) -> the bot idles when the dealt
    # hand reads poorly (run 28 match 1: 2 deploys in 136 s on a 2-card deck read). 9.0 is the measured middle.
    "cycle_at": 9.0,
    "cycle_min_gap": 1.0,
    "cycle_min_elixir": 0.0,
    "cycle_max_y": 600,
    "opening_seconds": 0.0,
    # The dealt deck is read from the hand, so per-slot margins are lower than in the ladder's fixed-deck matcher:
    # with the ladder bar (0.12) almost every campaign decision fell through to the LOW-CONF path, which picks the
    # cheapest card by slot - that is why run 23 defended with Miner six times in a row. The relabelled fixture
    # (docs/CAMPAIGN-READER.md) puts margin >=0.05 at 1.00 precision (0.02-0.05: 0.98), so use 0.05 here.
    "amb_margin": 0.05,
    "hand_gap_floor": 0.05,
    "defend_only_when_tower_threatened": True,
    # Evidence (2026-12-15, 14 banner-decided campaign matches): wins defended a median 13 times, losses 6; losses
    # also ended a median 166 s vs 201 s, i.e. towers fell early. 760 waited until the threat was at the tower.
    # 640 defends once a push crosses mid-arena, while 520 or higher in its own half is still cycled past.
    "defend_threat_y": 640,
}


def campaign_profile(version="9.12"):
    """Return a campaign (gold-objective) copy of a ladder strategy. Never mutates the ladder instance."""
    base = get(version)
    s = Strategy(**{k: v for k, v in vars(base).items() if not k.startswith("_")})
    s.version = f"{base.version}-campaign"
    s.name = "campaign-" + base.name
    s.notes = ("campaign (gold objective) copy of " + base.name +
               ": cheap elixir cycle, no ladder win-condition push, defence only for threats near a tower.")
    for k, v in CAMPAIGN_OVERRIDES.items():
        setattr(s, k, v)
    return s


def for_mode(version="9.12", mode="ladder"):
    """Strategy for a mode. ladder (default) returns the ladder registry entry untouched; campaign a gold copy."""
    m = (mode or "ladder").strip().lower()
    if m == "campaign":
        return campaign_profile(version)
    return get(version)
