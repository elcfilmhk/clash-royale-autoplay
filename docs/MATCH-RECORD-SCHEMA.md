# Match record schema — what we must capture to review strategy against 156k elite replays

Written after auditing `A1A2CV3/IL_Replay_1115` field by field. The point is *comparability*: every
measurement we want to make on our own play must exist in the same units as the elite dataset, or the
comparison is theatre.

## 1. What the elite dataset actually contains

`replays/part-*.parquet` — one row per battle (156,160 rows)

| column / payload field | meaning | usable? |
|---|---|---|
| `replay_tag` | battle id | yes — join key |
| `ranked_league` | Ultimate / Royal / Grand Champion | yes — strength proxy |
| `result`, `team_crowns`, `opponent_crowns` | outcome | yes |
| `battle.team.players[0].deck` | 8 × `{card_key, level}` | yes — **all level 16 (maxed)** |
| `battle.*.players[0].tower_card` | tower troop + level | yes |
| `battle.*.players[0].source_final_tower_hp` | `{king, princess0, princess1, total}` | yes — real tower HP, not crowns |
| `events[]` | `play_card` / `activate_ability` | yes — the core signal |
| `replay.duration.timeline_seconds` | match length | yes |
| `collection_battle.league`, `frozen_source` | provenance | partly |

Each event: `{source_index, replay_tick_20hz, time_seconds, side, kind, card_key, form_at_play,
source_fields{data_x,data_y,data_c,data_t,data_i,data_s}, coordinates{raw_royaleapi_units, native_world_units,
grid_cell_floor, subcell_offset_from_floor_center, inside_18x32_arena}}`.

**Coordinates.** Arena is 18 × 32 tiles; `raw_royaleapi_units` are per-side (own half y 0..16000), world units
are 1000/tile. This is the only coordinate space worth recording — screen pixels are meaningless without a
calibration that changes with device and layout.

### What the dataset is explicitly missing

From `audit.missing`, on 300/300 sampled battles:

| missing field | consequence |
|---|---|
| `battle_time` | no wall-clock timestamp — cannot align to seasons, patches or our own runs |
| `card_forms` | evolution state at play is `unknown` — cannot study evo timing |
| `rank`, `rating` | no trophy or ELO — "top ladder" is only the league label |
| — | README also states: **opening hands, card cycle order, random seeds and continuous battle state are absent** |

`audit.training_ready = false` for every sampled battle, precisely because there is no continuous state.

So the elite set gives us: **what was played, by whom, where, when (relative), and the final HP**. It does not
give elixir, hand rotation, unit tracks, or mid-match state.

## 2. What our bot records today

`runs/*.log` (free text, ~90 files) + `runs/frames/<HHMMSS>/*.jpg` + `runs/*.mp4`:

| we have | detail |
|---|---|
| decision trace | mode (DEFEND/COMBO/PUSH/CYCLE/SPELL…), card, target, `elixir_before`, human-readable reason |
| our elixir | generated / spent / leaked, per match — **the elite set has none of this** |
| our hand | 4 slots with per-slot confidence, rotation |
| deploy verification | confirmed / retried / gaveup / unaffordable |
| outcome | win/loss, crowns, "gold ours/theirs" (crown pixels, not HP) |
| vision | opponent unit tracks, archetype, per-card sighting counts |
| artefacts | frames at ~1.5 fps, a 2-minute mp4 for review |

### The gap, in one table

| dimension | elite dataset | our record | verdict |
|---|---|---|---|
| deck + levels | exact, both sides | our deck exact; opponent **inferred** from sightings | partial |
| play events | both sides, exact card + coordinates + tick | **ours only**; opponent plays are counts, not events | **gap** |
| coordinates | arena tiles, canonical | screen pixels | **gap — blocks every placement comparison** |
| timeline | 20 Hz ticks | wall-clock seconds with drift | partial |
| final tower HP | per tower, exact | crown-pixel proxy | **gap** |
| duration | exact | seconds | ok |
| elixir | absent | exact, ours | **we are richer** |
| hand state | absent | ours | **we are richer** |
| decision rationale | absent | present | **we are richer** |
| wall-clock time | absent | timestamps in logs | **we are richer** |
| evolution forms | absent | not tracked | equal |
| unit tracks | absent | partial (detector) | **we are richer** |

**Conclusion:** we cannot currently compare our *placements* or *opponent behaviour* to the elite set, because
our coordinates are screen pixels and our opponent plays are aggregated. Those two are the whole ballgame for
strategy review. Everything else, we already have more of than the dataset does.

## 3. The record format to adopt

One JSON object per match, written to `records/<YYYYMMDD>-<HHMMSS>-<id>.json`, plus the same fields flattened
to `records/records.parquet` for analysis.

```jsonc
{
  "match_id": "20261206-1100-b41m1",
  "started_at": "2026-12-06T11:00:12+08:00",     // we have this; the dataset does not
  "strategy": {"version": "7.23.0", "name": "play-from-three", "params_hash": "a1b2c3"},
  "deck": {"cards": [{"key": "giant", "level": 3}, ...], "tower": "tower-princess"},
  "opponent": {"deck_observed": [{"key": "minipekka", "count": 16}], "archetype": "swarm",
               "deck_inferred": false},
  "result": {"outcome": "loss", "team_crowns": 0, "opponent_crowns": 2,
             "tower_hp": {"ours": [2300, 0, 2400], "theirs": [2400, 2400]},
             "duration_s": 172.0},
  "events": [                                     // both sides, ordered by t
    {"t": 3.9, "side": "ours", "kind": "play_card", "card": "musketeer",
     "tile": {"x": 6.7, "y": 6.1}, "screen": {"x": 300, "y": 921},   // screen kept for replay overlay only
     "elixir_before": 7.6, "elixir_after": 3.6, "mode": "DEFEND",
     "verified": "confirmed", "reason": "DEFEND 1 threat(s) x=251 w=23"}
  ],
  "series": {                                     // sampled at ~1 Hz
    "elixir": [[0, 5.0], [5, 7.2], ...],
    "tower_hp_ours": [[0, 2400], ...],
    "tower_hp_theirs": [[0, 2400], ...]
  },
  "telemetry": {"deploys": 31, "deploys_per_min": 10.8, "elixir_generated": 79, "elixir_spent": 109,
                "leak_pct": 1, "unaffordable": 3, "idle_s": 12},
  "artefacts": {"video": "runs/b41-m1-loss.mp4", "frames": "runs/frames/103726"}
}
```

### Non-negotiable rules

1. **Record coordinates in arena tiles first**, screen pixels second. Tie the conversion to a calibration
   (`data/arena_calibration.json`: river screen-y, back-wall screen-y, left/right walls) so it survives a new
   tablet or a UI update.
2. **Record opponent plays as events**, not counts. The detector already produces per-track card names and
   coordinates; the log keeps only `[opp] swarm | units=17 …`. Emit an event when a *new* track is first seen.
3. **Record final tower HP**, read from the three tower bars at match end (the `>= 6 px` bar filter already
   exists) instead of crown pixels.
4. **Never fabricate a field.** Fields we cannot observe stay `null` — the audit table in the elite set is the
   model to follow: it says what is missing rather than guessing.
5. **One file per match, append-only.** Text logs stay; they are the raw trace, not the dataset.

## 4. What this unlocks

With opponent events + tile coordinates we can run the same measurements on ourselves that we ran on the elite
set: per-card defensive depth, tank→support gap, plays per minute, and — the one that matters for the current
loss pattern — **whether a push converts**, measured as tower HP delta in the 20 s after a tank play.

## 5. First comparison run (616 matches, 15,126 of our events vs 10.5M elite plays)

After converting our logs to the record format, the same measurement on both sources:

| card | elite defensive depth (tiles) | ours | delta | our n | elite n |
|---|---|---|---|---|---|
| Knight | 12.5 | **9.4** | −3.1 | 1,925 | 180,199 |
| Mini P.E.K.K.A | 13.5 | **—** | — | **0** | 74,061 |
| Musketeer | 7.5 | **9.4** | +1.9 | 549 | 47,660 |
| Archers | 7.5 | **9.4** | +1.9 | 786 | 42,291 |
| Minions | 13.5 | **9.4** | −4.1 | 1,876 | 26,677 |
| Giant | 14.5 | **9.4** | −5.1 | 118 | 50,557 |
| Fireball | 9.5 | 7.6 | −1.9 | 1 | 98,956 |

Three things fall out immediately:

1. **One depth for everything.** Elite play varies defensive depth 7.5 → 14.5 tiles by card role; ours is 9.4
   for every card. Melee is 3–5 tiles too deep (it meets the attacker at the tower instead of the river),
   ranged is ~2 tiles too shallow (it stands where the enemy arrives first).
2. **Mini P.E.K.K.A has never been deployed on defence** in 616 matches, while elite players use it 74,061 times.
   Our defence branch only reaches for it when a threat's health bar exceeds `tank_bar_width`.
3. **Tempo, corrected.** Counting clean events rather than the RESULT line (which double-counts retries):
   we play **25.1 cards per match**, elite plays **33.6 per side**. We under-play by ~25 %, the opposite of the
   earlier "48 per match" claim — that number counted retries and duplicated plays.

And one thing that is already right: **tank → follow-up is 100 % within 8 s, median 5.6 s** vs elite 100 % /
4.7 s. The support rule built in v7.9 works; the tank does not walk alone.
