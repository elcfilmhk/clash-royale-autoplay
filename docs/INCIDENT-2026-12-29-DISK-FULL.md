# Disk-full incident and log-loss postmortem (2026-12-29 03:00–03:55)

## What happened

At 2026-12-29 ~02:50 the runner wedged repeatedly. The visible symptom was
`mktemp failed … No space left on device` from the OCR helper, followed by the
runner idling on a result screen (`獲勝者！`) and logging `[not-battle]` frames
without ever writing a `RESULT:` line.

Root cause: the internal disk (228 GB, APFS `/System/Volumes/Data`) was at
**100 % capacity — 978 MiB free**. `runs/videos` had grown to **58 GB** and
`runs/frames` to 5.7 GB.

## Fixes applied

1. **Pruned 39,366 files, freed 65.2 GB** → disk 100 % → 67 % (65 GB free).
2. **`~/.hermes/scripts/cra-prune-videos.sh` rewritten.** Retention cut from
   3 days to **6 h for videos, 2 h for frames/live_frames/daily/deploys**, and
   it now covers `runs/frames/` and `runs/live_frames/` (previously videos
   only, which is why 58 GB accumulated).
3. **Cron `CR prune recordings` (job `4c6d816c0834`): every 180m → every 30m.**

## Log-loss incident (self-inflicted, same window)

The rewritten prune script built each target path with
`d, _, name = spec.rpartition("/")`. For the entry `$HOME/.hermes/cra/videos`
that yields `d = $HOME/.hermes/cra` — so the walk started at the **parent** of
`~/.hermes/cra` and deleted `~/.hermes/cra/daily/*.out`, i.e. the daily ladder
RESULT logs for 2026-12-23 → 2026-12-28.

**Lost:** raw per-match logs for 12-23 → 12-28 (~2,100 logged matches).
**Not lost:** all cumulative statistics in `docs/STATUS.md` (git-tracked weekly
reviews, e.g. the 2026-12-27 review at 2,600 matches / 38.9 %), plus every
number reported in the Telegram session history. Only the per-match raw logs
are gone; the win-rate evidence base survives.

**Fixed:** the script now splits on `|`, uses each entry as an **exact**
directory, walks only inside it, and hard-refuses any target whose basename is
not in the allow-list. Verified: a test run left all 4 log files intact.

**Added:** `~/.hermes/scripts/cra-backup-logs.sh` mirrors `~/.hermes/cra/daily/*.out`
to `/Volumes/Mac_extended2/strata/cra-logs/` hourly (cron `94b3950cc6c7`,
deliver=local). The external drive is used deliberately — the internal disk is
the constraint, and the logs are the only record of match outcomes.

## Rules to remember

- A wedge with `No space left on device` is a **disk** problem, not an OCR
  timeout. Check `df -h /System/Volumes/Data` first.
- The prune script must never be pointed at a parent directory. One path
  component error here destroyed the match history.
- Daily RESULT logs are the primary evidence for every win-rate claim — they
  get backed up hourly to the external drive.

## State at the time of writing

Lobby **2127** trophies (2000 → +127 over run 2's 15W–15L). Gold 205,991 ·
gems 915 · collection level 181. Deck (upgraded this session): Archers 10 ·
Spear Goblins 10 · Goblins 9 · Minions 9 · Musketeer 9 · Fireball 8 ·
Giant 8 · Mini P.E.K.K.A 8 (avg 3.4 elixir). Arm v7.28 "defence-reserve".
