# Campaign hand reader: from 4 known cards to 8

Status: proposal, no code changed. Measured with `env -u PYTHONPATH /opt/anaconda3/bin/python3`,
`autoplay/cards_hist.py` as-is, templates = all 120 assets.

## 0. TL;DR

The 4-card start is **not** a threshold failure. At battle start exactly four cards exist on screen and the
6 discovery snaps are identical frames (the hand is frozen). One of the four is unreadable at *any* margin
(0.000-0.003) and its art is not in `data/card_assets_150`; the other three read at margin 0.18/0.16/0.16.
The remaining four cards only exist after the hand cycles, so the fix has to be **temporal**: accumulate
confident sightings every frame (3 ms/frame) into a per-match vote table and decode the deck from that.

Measured on a replayed campaign match (`/tmp/camp`) at the existing `CONFIDENT_MARGIN=0.05`: union over
slots reaches **exactly 8 distinct cards** by observed frame 14 of 32 (m1) and 16 of 22 (m2), never a 9th
afterwards. At the current accept floor 0.02 the same frames give 13 and 11 distinct — so raising the
floor (not lowering it) is the first change.

## 1. What the code does today

| place | behaviour |
|---|---|
| `deck_discovery.discover_deck` | per frame, per slot: argmax over 120 templates, margin = top1-top2; accepts if margin >= `DEFAULT_MIN_MARGIN` (0.02); `CONFIDENT_MARGIN` (0.05) is only a flag, never a gate. Scans the 4 `SLOTS` only — the 下一張 preview is never scored. |
| `Runner._learn_campaign_deck` (runner.py:1535) | 6 snaps, 0.5 s apart, then `discover_deck(frames)`; keeps names with `confidence >= 0.3`; if < 4, falls back to `cards[:4]`. |
| `Runner._campaign_probe_deck` (runner.py:1510) | every `_probe_n % 25` main-loop frames. Measured loop = 662 ms/frame (log: `frame time: mean 662 ms`), so a probe fires every **~16.5 s** and feeds `discover_deck([frame])` — one frame. |
| growth | `cur.extend(added); self.campaign_deck = cur[:8]` — append-only, first 8 wins, no eviction. |
| `Senses.read` | `build_art_from(campaign_deck)` then injective `assign` over 4 slots; `amb = slot_margin < CRA_AMB_MARGIN (0.12)`; `amb` slots make the engine log `LOW-CONF` (engine.py:165,171). |

Why the log said 4 when only 3 were confident (`runs/camp_deck_0..5.png`, run 21 match 1): top-1/margin is
Bomb Tower 0.71/**0.183**, Cannon Cart 0.70/**0.159**, Rocket 0.62/**0.156**, Mega Minion 0.55/**0.000-0.003**
on all six snaps. The three pass, the fourth is rejected, and `if len(names) < 4: names = cards[:4]` pulls
Mega Minion back in as a guess. The fourth card's art (cost-2 plant/flower turret) is absent from the 120
assets — `suspicious-bush` (2 elixir) is not in `available_card_slugs()`: coverage gap, not a matcher bug.
Preview: `PREVIEW_SLOT` ((95,1190), same 67x82 box) reads Minions 0.497 at margin **0.013**; a vision check
of that crop says blue-hooded Wizard (cost 5). Do not wire the preview into discovery before re-fitting it.

## 2. Which bottleneck is it

1. **Visibility / time.** At t=0 only 4 cards exist, they never change during the 3 s discovery window, and
   one is unreadable. No threshold can make an 8-card deck from a frozen 4-card hand. Run 21 logs grew
   4 -> 5 at 55 s, -> 6 at 128 s, -> 7 at 165 s: with `every=25` frames (~16.5 s) a 160 s match gets ~9
   probes, each adding only if the new card is on screen *and* lit at that instant.
2. **The 0.02 accept floor is too low, not too high.** Dim/unaffordable cards read at margin ~0.002-0.013
   (`one_ready.png`, `low_grey.png`) and are correctly rejected, but noise just over 0.02 is admitted and
   pollutes the union.

Evidence that the *right* bar is already in the file — `hand_decoder` fixture, 4 frames x 4 slots, templates
= the true 4 cards + 4 random distractors (20 draws per frame, 260 slot reads): margin < 0.02 -> 0.58
correct (n=12); 0.02-0.05 -> 0.98 (n=47); 0.05-0.08 / 0.08-0.12 / >= 0.12 -> 1.00 each (n=27/89/144).

Slot accuracy: 0.981 (79/80) with 8 candidates, 1.000 with 4-card hands, 11/16 with 120 candidates — the
open-vocabulary argmax, not the margin rule, breaks the unreadable slot.

## 3. What is achievable (measured)

**Replay of one campaign match** (`/tmp/camp/0025-0056` = m1, 32 frames; `/tmp/camp/0092-0115` = m2, 22
frames; frames ~2.9 s apart, slots with edge energy < 18 skipped):

| seg | obs | distinct @0.02 | distinct @0.05 | frames to 8 @0.05 | distinct/slot @0.05 |
|---|---|---|---|---|---|
| m1 | 91 | 13 | **8** (no 9th in last 19 frames) | 14 of 32 (~40 s) | 1, 4, 4, 1 |
| m2 | 59 | 11 | **8** (no 9th afterwards) | 16 of 22 (~46 s) | 2, 1, 3, 3 |

m1's eight at 0.05: Dark Prince, Royal Delivery, Mother Witch, Poison, Executioner, Elixir Golem, Phoenix,
Cannon. The first four are confirmed by OCR of the event draft in the same frames (黑暗王子, 皇家快遞,
女巫姥姥, 飛斧屠夫) and `加農炮 1級` at 0029. Per-slot sets miss the deck (m1 slots 0, 3 showed 1 card each);
the union across slots is what hits 8.

**Temporal pooling lifts identity** — `data/synth_hand` (4000 labelled tiles, 8 cards, 30 per card), mean of
the 120-dim score row over k tiles of the same card: k=1 -> 0.646 (120-way) / 0.875 (8-way); k=5 -> 0.917 /
0.958; k=10 -> 0.938 / 1.000. Averaging turns a 65% single-frame read into >90%.

**LOW-CONF today:** 284 of 510 `^t=` decision lines across the 2026-12-15 campaign logs (55.7%), partly the
ambiguity gate, not the matcher: with a correct 8-card template set 55% of labelled slots sit at margin
0.05-0.12 — all correct (n=116, 1.00) — yet `CRA_AMB_MARGIN=0.12` marks each `amb`. In `/tmp/camp`, 131 of
488 scored slot-frames (27%) clear 0.05 with 120-template discovery (Senses' 8-template margins are larger;
the fixture has 77% of slots at >= 0.05). Caveat: `runs/frames/` clips are ladder matches with no reliable
per-clip deck label (120-vocab union converges on Party Rocket / Magic Archer, not `current-ladder`), so
they are used only for per-slot diversity (~4.5 distinct/slot).

## 4. Proposed change (P0, all inside the campaign path)

1. **Gate on the measured bar.** In `discover_deck`, accept a sighting only at `margin >= confident_margin`
   (0.05) when building a deck; keep 0.02 for diagnostics. Fixes the m1/m2 13->8 and 11->8 over-count;
   every accepted sighting is 1.00-accurate on the fixture.
2. **Progress the deck every frame, not every 25.** `discover_deck([frame])` costs **3.0 ms** (4 slots x 120
   templates, features cached) against a 662 ms loop. One probe/frame -> ~240 observations per 160 s match
   instead of ~9; the m1 replay needs 14.
3. **Keep votes, not a set.** Replace `cur.extend(added); cur[:8]` with `{name: [votes, sum_margin, max_margin]}`;
   rebuild templates from the **top 8 by (votes, mean_margin)** each probe (`build_art_from` is cached), so an
   early false positive can be evicted instead of frozen in.
4. **Decode with injectivity.** Take the 8 highest-voted names as the pool and keep `Senses.read`'s `assign`.
   A card cannot fill two slots in one frame; a name proposed twice counts once. Stops the
   `Knight, Knight, Knight, Knight` collapse when the pool is small.
5. **Leave the preview out for now.** Free 5th card at t=0, but margin 0.013 and a wrong top-1; re-fit
   `PREVIEW_SLOT` (portrait drawn smaller than a hand card) and re-measure first.
6. **P1 — lower `CRA_AMB_MARGIN` to 0.05** (or `0.05 + 0.05 * (n_tpl/8)`); 0.05-0.12 reads are 100% correct
   on the fixture. Expected to cut the 55.7% LOW-CONF decision share to ~25-30% (the slots that never clear
   0.05 — 27% of scored slot-frames in `/tmp/camp`), not to zero.
7. **P1 — add missing art.** No slug matches the battle-start slot 4 (never above 0.003 margin); adding it
   (candidate `suspicious-bush`, 2 elixir — check the full CR list) removes a permanent blind slot.

### Code sketch (not applied)
```python
# deck_discovery.py — one accumulator, no new deps
class DeckVotes:
    def __init__(self): self.v = {}          # name -> [votes, sum_margin, max_margin]
    def observe(self, frame, templates, min_margin=CONFIDENT_MARGIN):
        pil = _as_pil(frame); arr = np.asarray(pil)
        S = cards_hist.score_matrix_art(pil, templates, [c for c, _ in SLOTS], SLOTS[0][1], HAND_HW, HAND_HH)
        claimed = set()
        for i, (cx, cy) in enumerate(SLOTS):
            if _slot_edge_energy(arr, cx, cy) < 18.0: continue
            row = S[i]; o = np.argsort(row)[::-1]
            j, m = int(o[0]), float(row[o[0]] - row[o[1]])
            if m < min_margin or templates[j][0] in claimed: continue   # injective per frame
            claimed.add(templates[j][0])
            st = self.v.setdefault(templates[j][0], [0, 0.0, 0.0]); st[0] += 1; st[1] += m; st[2] = max(st[2], m)
    def names(self, k=8):
        return [n for n, _ in sorted(self.v.items(), key=lambda kv: (-kv[1][0], -kv[1][1] / kv[1][0]))[:k]]
# runner.py: self._deck_votes = DeckVotes() per match, then every frame in campaign mode
self._deck_votes.observe(frame, self._all120)
names = self._deck_votes.names(8)
if names != self.campaign_deck:
    self.campaign_deck = names; self.sen.tpl = build_art_from(names)
    print(f"  [campaign] deck {len(names)}: {' · '.join(names)}")
```

`_learn_campaign_deck` can seed the same accumulator from its 6 snaps (adds the 3 confident start cards once,
instead of the 3-plus-one-guess it adds now).

## 5. Expected numbers

| | now | after P0 |
|---|---|---|
| deck after battle-start snaps | 3 confident (+1 guess) | 3 confident, no guess |
| distinct deck cards @ 60 s (of 8) | 4-5 (run 21: 5 @ 55 s) | **8** (m1 frame 14, m2 frame 16; ~40-46 s at 2.9 s sampling) |
| accepted sighting accuracy | 0.98 at 0.02 (fixture) | **1.00 at 0.05** (fixture n=260) |
| spurious names in pool | 13/11 distinct per match (m1/m2 @0.02) | 8, none after reaching 8 |
| LOW-CONF decision share | 55.7% (284/510) | ~25-30% estimated (slots that never clear 0.05) |
| unreadable slot | 1 of 4 at battle start | same until P1 adds the asset |

What this does **not** buy: the 4-slot hand is already 0.98 accurate with a correct 8-card pool. The win is
that the pool is right from ~45 s instead of 7/8 at the end, so the event chooser and deploy engine see 8
templates instead of 4-6 for half of every match. Next after that: an open-vocabulary head on
`synth_hand`-style tiles for all 120 cards (`hand_cnn2.pt` is 8-class), to make a single frame reliable.
