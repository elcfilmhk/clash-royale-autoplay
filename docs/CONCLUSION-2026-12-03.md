# Conclusion — 2026-12-03

What 142 live matches say about this bot, and what to do next. Numbers come from `runs/results.jsonl`; every
claim here is reproducible with the commands at the bottom.

## 1. Where it stands

**173 live matches: 55W–118L (31.8%).** Milestone M1 (5 consecutive wins) is **not reached**; the best streak is
**4** (v6.3.0, one series). M2 (7) is untouched.

| version | plan | live record |
|---|---|---|
| v3.0.0 | counterpush + spells | 3W/6L (33%) |
| v3.1 – v4.1 | pressure / patient / tower-aware / intercept | 0W/11L |
| v5.0.0 | air-aware finisher | 1W/7L (13%) |
| v6.0.0 | cycle-control | 0W/3L |
| v6.1.0 | gate-half-clear | 1W/3L (25%) |
| v6.2.0 | pressure | 4W/1L (80%, n=5) |
| **v6.3.0** | **cycle-only** | **27W/40L (40%)** |
| v6.5.0 | cycle + one-card defence | 6W/14L (30%) |
| v6.6.0 | paired cycle (8.5 elixir) | 1W/12L (8%) |
| v6.7.0 | fast cycle (5.0 elixir) | 6W/6L (33%) |
| v6.8.0 | cycle + search-chosen cell | **9W/10L (47%)**, best streak 3 — 1W/9L of its first run is void (coordinate bug) |

## 2. What is established

1. **Perception was the first wall, and it is fixed.** The HP-bar detector reported 0–1 enemy troops on frames
   that contained a P.E.K.K.A, a Musketeer and Goblins. `unit.onnx` + `side.onnx` reports 5–13 per frame with a
   side. Nothing above 3W–18L was possible before this.
2. **Deploy rate is the variable that tracks the result.** Wins run 8–12 deploys/min; losses run below 6. Every
   version that slowed the cycle down (v6.5 defence, v6.6 pairing) lost more.
3. **The games are all-or-nothing, and the split is decided by damage dealt.** Wins deal ~14,000 (three
   crowns); losses deal **exactly 0** and concede ~14,700. There is no close game in the data — the policy
   either snowballs a cycle past the opponent's defence or it never lands a hit.
4. **Defence, as implemented, is a losing trade.** v6.5 spent 70–80% of its deploys defending and dealt 0
   damage in every loss. This matches the offline replay ladder (v5/v6 ≈ 40–45% vs cycle-only 66.7%).
5. **Offline and online disagree, and the reason is known.** 1-ply search scores 86.7% against the replay
   corpus, but the same scoring placed every card in the wrong half live (an inverted y axis) and, once fixed,
   collapses to one cell. Replay opponents never punish a bad placement, so the harness cannot rank policies
   that differ in placement, defence or timing — it only ranks "does it cycle".
6. **Card levels matter and are unmeasured.** `data/collection.json` still has `null` levels. Apple Vision OCR
   reads them (`tools/read_collection.py`, 6/6 cards), but card *identity* needs one labelling pass over the
   crops. Until then, "change strategy by card level" cannot be tested.

## 3. What cannot be concluded

- **That 5 (or 7) straight is reachable with the current deck at the current levels.** At a 40% win rate, five
  in a row is ~1% per attempt; the single 4-streak is consistent with luck at that rate. Concluding otherwise
  from 45 wins would be reading noise.
- **That the search/learned policy is the answer.** It is the only untested lever with upside, and its live
  attempt failed on a bug, not on principle — but "not yet disproven" is not "likely to work".
- Anything about **opponent archetypes**: the archetype screen spans only 74–82%, i.e. the harness cannot see
  the matchup effect that live play clearly has.

## 4. Recommendation

**Stop tuning rules. The rule family has been explored and it tops out around 40%.** The next three moves, in
order of expected value per effort:

1. **Raise the win rate above 50% before chasing streaks.** A streak target on a 40% policy is a lottery; at
   60% it is an engineering problem. v6.7 (fast cycle) is the last cheap test in this family — if it lands
   near 50%, keep it; if not, freeze v6.3 as the baseline and move on.
2. **Fix the collection read, then play the deck that matches our levels.** Levels are read by OCR today;
   one labelling pass of `shots/cards/` makes identity automatic. With levels known, the upgrade plan becomes
   a real budget (`docs/CARD-PLAN.md`) and the "strategy by card level" idea becomes testable.
3. **Rebuild the search score before any further device work on it.** It needs survivability (does the placed
   unit still exist at the horizon?) and a legality filter that cannot collapse to one cell; then it should be
   validated on the *live* damage-dealt column, not on replay win rate.

## 5. Reproduce

```bash
cd simlab && N_MATCHES=200 DELAY=30 python leaderboard.py     # paired CI vs the reference
cd simlab && N_MATCHES=60 python replay_opponents.py          # 60 real attack sequences
cd simlab && N_MATCHES=120 POLICY=cycle python archetypes.py  # win rate by opponent deck type
python -m autoplay --version v6.3 --matches 5 --attended      # live series (attended only)
```

Per-match rows: `runs/results.jsonl`. Series logs: `runs/series-*.log`. Exit diagnostics (what the screen
showed when the loop gave up): `runs/miss-*.jpg` + the token dump in the log.
