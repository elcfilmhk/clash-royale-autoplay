# DAILY CYCLE — upgrade → play → review → upgrade

Started 2026-12-09. Goal: climb the ladder by making the deck stronger *and* the policy better, one measured
change per day, without a human in the loop for the routine parts.

## Why upgrades are in the loop at all

Two blocks of data (95 matches) say the policy is not the binding constraint at 43–46%: wins and losses deploy
about the same. What separates this account from its opponents is *levels* — a deck of 6級 cards and a level-2
tower against 8–9級 cards and level-4 towers. `tools/upgrade_plan.py` says 10 cards are upgradeable today,
5 of them in the ladder deck, for roughly 9k gold against a 70k spendable balance. That is the cheapest real
power available, and it is wasted if nobody spends it.

## The cycle

| time (HKT) | phase | who | output |
|---|---|---|---|
| 08:00 | **upgrade pass** | agent cron | cards upgraded, `data/collection.json` + `docs/UPGRADE-LOG.md` updated, block launched detached |
| ~08:20 | **block** | `cra-daily-block.sh` (detached) | 50 matches on the pin, `~/.hermes/cra/daily/<date>.json` |
| 11:15 | **review** | agent cron | verdict on the block, one strategy decision, Telegram report |
| Sun 19:00 | **weekly review** | agent cron | trend, deck plan, next week's target |

Each phase is separate on purpose: the block takes ~2.5 h and cron runs are short; a crashed block must not
silently count as a finished day (the chain aborts when a block records <3 results).

## Upgrade rules (the actuator)

1. `python3 tools/upgrade_plan.py --json` gives the worklist, deck cards first.
2. Never spend below a **20,000 gold reserve** (`--reserve`, default).
3. Read the real price off the card panel (`升級 使用 N`). Do **not** trust a hardcoded price table — prices
   differ by rarity and change with updates. Refuse anything above the remaining budget.
4. After each purchase, **verify the level changed** and gold fell by the amount read. A gold drop alone is not
   proof (the 2026-12-08 pass spent 5,050 and could not confirm which cards moved).
5. **Hard stops:** never tap `領取` (opens the paid 歡迎特惠包), never open `皇室通行券` (opens Google Play
   payment), and if a gem sheet appears, BACK out and end the pass. **Gems must stay 380.**
6. Card copies come from chests and the shop; when the copies block is empty the pass does nothing and says so.

## Review rules (the reviewer)

- Report **verdict first**, then numbers: W–L with the Wilson interval, longest win streak, deploy:defend split,
  trophy before → after, and the tournament of the last 10 results.
- Compare against the previous block on the same build. A change is kept only if the direction holds across
  **two** blocks; one block at 40–58% is noise (Fisher p ≈ 0.15 at n≈45).
- Nominate **one** strategy change per day, never a pile. Record the confound when the evidence is correlational.
- If the block never ran, say so plainly — a missing block is not a bad block.

## Known limits

- Unattended ranked play is against Supercell's ToS; the runner's `--attended` flag is passed by the script, so
  the supervision it asks for is nominal. This is a research project on a private account.
- `trophy_delta` in `results.jsonl` is unreliable (it has stored +7481). Trophies come from the lobby OCR.
- The tablet is single-occupancy: upgrades, blocks and manual work must never overlap.
