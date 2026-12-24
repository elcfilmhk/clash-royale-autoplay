# Upgrade plan review — 2026-12-18 (live data, not the snapshot)

This review was requested as: *review the upgrade plan, upgrade the deck or switch the deck for better
results, try a different strategy, reach 1300 trophies.*

Everything below is measured from the live tablet on 2026-12-18 unless it says "documented", which marks
a claim carried over from an earlier session and therefore not re-verified today.

## 0. What was wrong with the plan before this review

`data/collection.json` (the file every upgrade tool reads) was **6 days stale and materially wrong**:

| | file said (2026-12-12) | live screen (2026-12-18) |
|---|---|---|
| cards owned | 19 / 124 | **26 / 124** |
| live deck | Knight, Archers, Minions, Spear Goblins, **Valkyrie**, Giant, Mini P.E.K.K.A, Musketeer | Goblins, Archers, Minions, Spear Goblins, Fireball, Giant, Mini P.E.K.K.A, Musketeer |

Seven cards were never recorded and one deck card was wrong. Any plan built on that file was planning
against fiction. `tools/live_census.py` (new) reads the collection screen live: Apple Vision OCR for the
level badge and copy counter, ORB matching against official RoyaleAPI art for identity.

**The copy counter needs care.** The raw screen OCR truncates digits — a level-7 card read as `298/4`,
which no upgrade table can contain. `tools/zoom_counters.py` re-reads each counter from a zoomed,
thresholded crop and votes across three crop variants. Even so, three of 21 tiles stay ambiguous, so
**the collection census is usable for ranking but is not a licence to spend gold.** Spending is gated on
the in-game card panel, not on this file.

## 1. The finding that decides the deck question: the ladder deck is copy-frozen

Live `出戰牌組` grid, all eight slots:

| slot | card | level | copies | upgradeable? |
|---|---|---|---|---|
| 1 | Goblins | 6 | 75/100 | no |
| 2 | Archers | 9 | 179/800 | no |
| 3 | Minions | 7 | 4/200 | no |
| 4 | Spear Goblins | 8 | 63/400 | no |
| 5 | Fireball | 6 | 0/20 | no |
| 6 | Giant | 6 | 2/20 | no |
| 7 | Mini P.E.K.K.A | 7 | 0/50 | no |
| 8 | Musketeer | 6 | 3/20 | no |

**Zero of eight slots can be upgraded.** Gold cannot buy a single level for the deck that is actually
equipped. That is not a shortage of gold (149,697 on hand) — it is a shortage of *copies*, and copies
come from chests, rewards and requests, not from the wallet.

The live collection does contain cards that *are* copy-ready — the census found ten tiles where
`owned >= needed`, including Goblin Hut, Tombstone, Mega Minion, Barbarians and Skeleton Dragons. Those
are the cards gold can actually buy levels for. **A deck built from copy-ready cards is therefore the
only way to spend the gold productively.** `docs/UPGRADE-PLAN.md` reached the same conclusion from the
other direction and named the deck: `battle-ram-bridge`
(Battle Ram · Valkyrie · Goblins · Cannon · Musketeer · Archers · Minions · Spear Goblins).

## 2. The finding that decides the strategy question: the bot is half-blind

`autoplay/runner.py` writes a `[sense]` audit line every 30 frames. Across today's six ladder blocks
(278 audit lines):

- **60% of audits saw zero enemy units**
- **87% saw zero threats**; mean threats per audit **0.14**
- mean enemy units per audit **0.51**

`threats` is not decoration — `autoplay/engine.py` feeds it straight into the DEFEND gate (line 361) and
the push-clear gate (line 560). With a mean of 0.14, the defence gate mostly has nothing to gate on, which
is exactly the recurring `defence-starved: 1 defends in 201s` warning in today's logs.

The cause is documented and fixable. `autoplay/senses.py` line 217 adds an ONNX unit detector as a second
opinion, but it is **opt-in behind `CRA_ONNX_UNITS=1`**, and the models were only restored on 2026-12-13.
**No ladder run in this repo has ever set it.** The architecture doc's own verdict: *"cheap enough to
leave on"* (11 ms/frame).

Measured on 16 **live** frames captured during today's match 5:

| | HP-bar detector only | + ONNX |
|---|---|---|
| frames with ≥1 enemy unit | 7 / 16 | **14 / 16** |
| mean enemy units | 0.44 | **1.31** |
| frames with a threat the bar detector missed | — | **3** (plus 1 more that both missed) |

And on 200 recorded frames (`runs/frames`): frames with an enemy detection 167 → 191, mean enemy units
2.33 → 3.65, at 29 ms/frame.

**This is the cheapest untried lever in the whole repo, and it sits directly upstream of the input that
`docs/BLOCK-60-VERDICT.md` names as the ceiling of every arm** ("the enemy/threat detector reports
`threats=0` in every sampled frame").

## 3. What the evidence says about deck choice itself

`docs/DECK-META-WINRATES.md` checked 156,160 ranked replays and found our exact deck has **0** battles in
the sample, that no deck we own shares ≥5 of our 8 cards, and that **every winning deck runs evolutions
or heroes — we own none.** Its conclusion: *deck selection among the cards we own is not the lever on win
rate; card levels and evolutions are.*

That cuts against the idea that swapping to a different owned deck will itself lift the win rate. It does
not argue against switching: it argues that the switch has to be justified by **levelling**, not by
archetype. The `battle-ram-bridge` deck is exactly the deck where levels are purchasable — Cannon
114/100, Battle Ram 26/20 and Goblin Hut 65/2 are copy-ready per the documented measurements, so gold buys
levels there in a way it cannot for `spear-giant`.

`docs/STATUS.md` also records that **card levels as a win-rate lever failed to replicate** (block 60's
55.0% did not hold over the next six blocks). So the honest expectation is: a deck swap plus gold
upgrades is worth trying, but it is not a guaranteed win-rate fix, and it must be measured like any other
arm.

## 3b. The defect this review actually found (and fixed as v13.0)

While reviewing, the arm-by-arm numbers turned up a contradiction inside v9.12 itself:

    cycle_at = 5.0            spend elixir on a cheap card once the bar passes 5.0
    giant_min_elixir = 9.0    the Giant may only be played at 9.0 elixir

Clash Royale regenerates 1 elixir per 2.8 s at 1x, so if the bot spends the bar at 5.0 the bar
never reaches 9.0 and **a 9-elixir Giant push is unreachable for almost the whole match**. The
`hold_for_wincon` machinery in `autoplay/engine.py` exists to prevent exactly this, but its hold
window was hard-coded at 4.0 s - shorter than the 7.0 s needed to climb 7.0 -> 9.0 - so the hold
always expired before the push threshold.

Reproduced offline against the shipping `decide()` (`tools/push_starvation.py`): at 1x elixir the
Giant was pushed **0 times** in a 3-minute match; at 2x it was pushed, because 2x regen fits inside
the 4 s window. The live logs agreed exactly:

| measurement (76 ladder matches, 2026-12-18) | value |
|---|---|
| Giant deploys | **30 of 2,014 (1.5%)** |
| matches with **no** win-condition push | **46 of 76** |
| pushes that landed in the first 5 s | **95%** |

So the deck's only win condition was spent in the opening (the one window where the bar reads
full) and was then unaffordable for the remaining ~90 s. That is the same signature
`docs/BLOCK-60-VERDICT.md` records from the other side: *"every loss scored zero crowns"*.

**v13.0 `banked-wincon`** banks elixir instead of spending it (`cycle_min_elixir` 7.0), puts the
push threshold inside the band the bar can hold at 1x (7.0), and makes the hold budget a strategy
field (`wincon_hold_budget`) instead of a hard-coded 4.0 s. Offline replay, 3-minute match at 1x:
**pushes 0 -> 4**, deploys 26 -> 23, idle 154 -> 157 s.

Live, the first v13.0 block moved the pushes out of the opening and into the mid-game
(t = 111, 122, 128, 133, 135, 137, 143, 155, 161 s), and each push was followed by a support
card (Musketeer / Archers / Minions) rather than a lone Giant.

**The conversion signal moved too** (crowns from `gold ours/theirs`, ~4,800 per crown):

| | v9.12 block | v13.0 block |
|---|---|---|
| our crowns, losses | 0.58 | **1.32** |
| zero-crown losses | 2/5 | **1/6** |

Win rate is 4W-6L vs 5W-5L - **n=10 is noise and no claim is made either way.** The mechanism
moved, which is the thing this review can defend; the win rate needs the repo's pre-registered
rule (>=55%, CI lower bound >48%, two consecutive 30-match blocks) before anyone says the arm won.

## 3c. The arithmetic of the 1300 target, at today's trophy level

The trophy economics changed with the trophy level, and this is the number that decides how many
matches 1300 costs. `docs/BLOCK-60-VERDICT.md` measured a win at ~+30 and a **loss at -13 to -21**
at 666-1001 trophies. Today's logged deltas (31 wins, 83 losses) are:

    win  +29.6 mean   (set: 29, 30, 31, 32, 33)
    loss -28.4 mean   (set: -6, -15, -16, -25, -27, -28, -29, -30, -32, -33)

**A loss now costs almost exactly what a win pays.** So the "trophies are net-positive at 50%"
finding does not hold at 1000+ trophies:

| win rate | trophies per 10 matches | matches to go from 1000 to 1300 |
|---|---|---|
| 50% | +6 | ~500 (never really climbs) |
| **55%** | **+35** | **~86** |
| 60% | +64 | ~47 |
| 65% | +93 | ~32 |

**1300 needs a sustained ~55% win rate, not a lucky block.** At 55% it is roughly 8-9 blocks of 10
matches, which is achievable; at 50% the account oscillates around 1000-1100, which is exactly what
the last three days show. This is why the win-condition defect mattered: it was capping the
*crowns scored in losses*, and crowns are what decide a close match.

## 3d. The ONNX arm: turned on, measured, and REJECTED on the first block

`CRA_ONNX_UNITS=1` did what the offline measurement predicted - and the block was **worse**.

| | run29 (no ONNX) | run30 (+ ONNX) |
|---|---|---|
| record | 6W-4L | **2W-9L** |
| mean enemy units / sense line | 0.64 | **1.07** |
| mean threats / sense line | 0.05 | **0.22** |
| zero-enemy sense lines | 26 / 39 | **17 / 45** |
| defends in a losing match | 8-14 | **26-36** |

The perception did improve in exactly the direction the detector was meant to move it (zero-enemy
lines 67% -> 38%, threats 4x). The *behaviour* that followed is the problem: defends roughly doubled
and the win rate collapsed. With `threats` woken up, the DEFEND gate at `autoplay/engine.py:361` fires
far more often, so the bot spends the bar on defence and never banks the 7.0 elixir the win condition
now needs. That is the win-condition starvation this review started from, arriving from the other side.

So the ONNX detector is **not** a free win and must not be left on by default. If it is revisited it
should be paired with a defence budget, not switched on alone. For now: **v13.0 stays, ONNX off**.

## 3e. Where the arm stands after three blocks

| block | strategy | record | lobby |
|---|---|---|---|
| run28 | v13.0 | 4W-6L | 1000 |
| run29 | v13.0 | 6W-4L | 1120 |
| run30 | v13.0 + ONNX | 2W-9L | 1000 |
| run31 | v13.0 | running | - |

v13.0 alone: **10W-10L over 20 matches** - still exactly break-even, as §3c predicts a 50% arm must
be. The pre-registered acceptance bar (>=55%, CI lower bound >48%, over two consecutive 30-match
blocks) is **not met**, and nothing here says it was. One more v13.0 block completes a 30-match
sample; if that lands at ~50% the arm is a refutation, not a success, and the deck switch (the
`battle-ram-bridge` deck, where Cannon and Battle Ram are copy-ready) becomes the next thing to try.

## 3f. The deck switch, done (2026-12-18)

The ladder deck was switched to the B deck by reading every step off the screen instead of blind-tapping
(the 2026-12-05 attempt left the deck at seven cards because the picker is art-only and its tiles are cut
off at the sheet's edge). This time:

1. the library sheet was dragged up so the tiles were fully on screen, then each tile was named by ORB
   against official card art (`tools/match_cards.py`); two tiles the matcher could not name (Cannon,
   low margin) were confirmed by comparing the crop side-by-side with the official asset;
2. each swap was done as *tap slot -> 移除 -> find the replacement in the library -> tap -> 使用 -> 確定*,
   with the deck read back (`tools/capture_deck.py`) after every step - the deck never dropped below 7 cards
   and always came back to 8;
3. three swaps: Fireball -> Battle Ram, Giant -> Valkyrie, Mini P.E.K.K.A -> Cannon. The live order is

   Goblins, Archers, Minions, Spear Goblins, Battle Ram, Valkyrie, Cannon, Musketeer  (avg 3.1)

   which is the `battle-ram-bridge` card list in a different slot order. `data/decks.json` gained
   `battle-ram-live` with that exact order (the hand templates crop by slot position, so order matters),
   and `autoplay/deck1.png` was re-captured from the deck screen with `capture_deck.py --write`.

**The same defect was waiting on the B deck.** v10.0 sets `wincon_card=Battle Ram`, `giant_min_elixir=7.0`
but `wincon_min_elixir=9.0` with `cycle_at=5.0` - the identical unreachable threshold. Run 32 (first block on
the new deck, v10.0) showed it: the Ram is deployed as a *cycle* card at 5.2 elixir, never as a PUSH.
**v14.0** `battle-ram-banked` is v10.0 with v13.0's elixir settings (`cycle_min_elixir`, `wincon_min_elixir`,
`giant_min_elixir`, `wincon_hold_budget` all 7.0) and is the arm for the next block.

Card levels on the new deck (live): Goblins 9, Archers 9, Minions 7, Spear Goblins 8, Battle Ram 7,
Valkyrie 6, Cannon 7, Musketeer 6. Battle Ram showed **64/20 copies** and Cannon **7級** in the collection
detail - the Ram's 升級 button costs 2,000 gold and is available. No gold was spent during the switch.

## 3g. v14.0 refuted, gold spent on two levels (2026-12-18, later)

**v14.0 was a refutation.** Run 34 (battle-ram-live, v14.0) went **2W-8L** with 22 `PUSH Battle Ram`
events logged - the elixir banking the v13.0 fix calls for does not work on this deck. Trophies 1037 ->
1060 only because the losses were small. The arm is **reverted to v10.0** (10W-10L over two blocks
before it), which stays the standing strategy for `battle-ram-live`.

**Gold spent (no gems, 560 unchanged):**

| card | level | cost | copies |
|---|---|---|---|
| Battle Ram | 7 -> **8** | 2,000 gold | 162/50 -> 0/100 |
| Valkyrie | 6 -> **7** | 1,000 gold | 64/20 -> 0/50 |

Gold 149,697 -> 146,697. (Battle Ram's first upgrade attempt was rolled back by a `失去連線`
disconnect after the tablet's CLP captive portal expired; the portal was re-authed via Wi-Fi settings
-> Internet@CLP -> Agree, the game reloaded, and the upgrade redone and confirmed on the card page.)

Deck levels now: Goblins 9, Archers 9, Minions 7, Spear Goblins 8, Battle Ram 8, Valkyrie 7, Cannon 7,
Musketeer 6.

## 3h. v15.0 refuted too; every arm is ~50% (2026-12-18, end of day)

| arm | deck | record | lobby after |
|---|---|---|---|
| v13.0 | spear-giant | 13W-16L (3 blocks) | ~1030 |
| v13.0 + ONNX | spear-giant | 2W-9L | 1000 |
| v10.0 | battle-ram-live | 19W-19L (4 blocks incl. 2 stale discards) | 1032 |
| v14.0 | battle-ram-live | 2W-8L | 1060 |
| v15.0 | battle-ram-live | 3W-6L | 1030 |

The offline sweep's candidate (cycle floor 6.5, 7 supported pushes at 1x) went 3W-6L live. Every
arm on both decks sits at ~50%; the target (1300) is not reached and nothing here claims it is.
Standing arm is back to **v10.0** (best of the B-deck arms), deck battle-ram-live with Battle Ram 8 /
Valkyrie 7.

The remaining ceiling per `docs/BLOCK-60-VERDICT.md` is the hand reader (identity flips on 15-75% of
frames) - a bigger job than another threshold sweep.

## 3i. The opening 30 s is NOT different in wins and losses (measured 2026-12-19)

Following the 2026-12-18 recording review's recommendation to look at the first 30 s of the losses, the
v9.12 ladder logs (124W-120L) were split by outcome and the decisions in t <= 30 s compared:

| first 30 s | wins | losses |
|---|---|---|
| deploys | 6.0 | 6.1 |
| defends | 1.1 | 1.1 |
| PUSH events | 0.40 | 0.41 |
| first deploy | 2.0 s | 2.0 s |
| card mix | Goblins/Spear Goblins/Minions/Archers dominate, same order | identical |

So the bot plays the same opening in wins and losses, including the 48 losses that concede a tower inside
30 s (deploys 6.1, defends 1.1, same cards). **There is no distinct opening deploy pattern to fix.**

Where the deploy gap sits by window: 0-30 s 6.0 vs 6.1; 30-60 s 4.7 vs 4.5; 60-120 s 9.5 vs 8.5; 120 s+
12.3 vs 6.6. But losses are shorter: mean duration 136 s vs 166 s (median 138 vs 173), and 32/104 losses
end before 120 s. Per minute of match the rate is 10.4 (wins) vs 9.6 (losses) deploys/min - an 8% gap, not
the 23.6-vs-29.3 raw difference the summary quoted. "It dies without acting" is mostly a duration artefact.

What this means: the early-tower collapse is not caused by a different opening policy. The next probe has
to look at the exchange itself (who they played, where our defence went, tower HP at 20-30 s), not at the
opening deploy list.

## 4. Plan for the next blocks

1. **Turn the enemy detector on.** `CRA_ONNX_UNITS=1` on the next ladder block, same deck, same strategy.
   It is a perception fix with a measured effect on the exact input the repo says is the bottleneck, and
   it changes no strategy rule — so it is a clean single-variable arm.
2. **Equipping `battle-ram-bridge`** is the deck change the upgrade plan already justifies. It must be
   done by *reading* the picker (the card picker exposes no text and its tiles are ~70 px, which is why a
   blind tap once left the deck at seven cards and the game refused to start a battle), and the deck must
   be verified as eight distinct cards with `tools/equip_check.py` before any match is played.
3. **Upgrade order** once the deck is equipped: win condition first (Battle Ram), then what keeps it
   alive (Cannon, Valkyrie), then the spell, then cycle cards — the order `docs/UPGRADE-PLAN.md` §3 gives.
   Gold only. Never gems (560 baseline). Never `透過皇室通行券解鎖`.
4. **Judge it the pre-registered way** (`docs/STATUS.md`): accept an arm at **≥55% with CI lower bound
   >48%** over two consecutive 30-match blocks. Do not read a single 10-match block as signal.

## 5. Honest limits

- The census copy counters still carry OCR risk; **no gold is spent until the in-game card panel agrees**.
- The collection screen scrolls in pages and the census read 3 pages / 21 tiles of 26 owned cards; five
  tiles were never resolved. A card could exist that is copy-ready and was not seen.
- `docs/STATUS.md` records two separate refutations of the two obvious levers (card levels, arm tuning),
  and `docs/BLOCK-60-VERDICT.md` records that the hand reader flips identity on 15–75% of frames. If
  turning on the enemy detector also fails to move the number, the remaining bottleneck is the hand
  reader, and that is a bigger job than a deck swap.
- Nothing here is a promise of 1300. It is a ranked list of the levers that are actually untried.
