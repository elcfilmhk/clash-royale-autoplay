# SSL v2 embedding — independent stress test

Re-runs `tools/ssl_embed_eval.py` at larger clip counts, adds a clip-level bootstrap on the
matcher−embed difference, and splits flips by whether a play happened.

Harness: `analysis/ssl_embed_stress.py` (same model `data/hand_ssl.pt`, same k-means k=8
`random_state=0`, same tile pipeline as the original tool; it only records per-clip / per-edge
structure so the bootstrap and play split are possible). Model and bot code untouched.

Environment: `env -u PYTHONPATH PYTHONPATH=. OMP_NUM_THREADS=1 /opt/anaconda3/bin/python3`,
clips from `~/.hermes/cra/videos` (`*_web.mp4`, 420×704), fps = 1.

The metric is temporal flip rate: fraction of the 4 slot-tiles whose assigned identity changes
between consecutive sampled frames (lower = more stable = better).

---

## 1. Flip rates at n = 4 / 8 / 12

| source | clips | frames | tiles compared | pixels | matcher | embed |
|---|---|---|---|---|---|---|
| original tool, n=8  | 8  | 875  | 3468 | 23.0% | 19.7% | 10.5% |
| original tool, n=12 | 12 | 1312 | 5200 | 24.1% | 20.1% | 10.7% |
| harness, n=4  | 4  | 335  | 1324 | 23.7% | 18.6% | 11.0% |
| harness, n=8  | 8  | 875  | 3468 | 23.0% | 19.7% | 10.5% |
| harness, n=12 | 12 | 1312 | 5200 | 24.1% | 20.1% | 10.7% |

The harness reproduces the original tool to the digit at n=8 and n=12. Embed is the most stable
representation at every size; matcher sits between pixels and embed; the ordering
embed < matcher < pixels is stable from 4 to 12 clips.

---

## 2. Bootstrap: matcher flips − embed flips

Clips resampled with replacement 200×, pooled flip rate recomputed per resample, difference
reported in percentage points (positive = matcher flips more than embed, i.e. embed better).

| clips | mean diff | 95% interval | verdict |
|---|---|---|---|
| 8  | +9.24 pp | [+7.11, +11.48] pp | excludes zero |
| 12 | +9.47 pp | [+7.06, +11.52] pp | excludes zero |

The 95% interval excludes zero at both sizes, so "embed beats matcher" **is** established on this
corpus — the advantage is ~7–11 pp and does not depend on which clips happen to be sampled.

---

## 3. Flip rate at plays vs away from plays

Plays detected via the elixir bar (420×704 frames, pink bar at y≈692, span x 49→390 ≈ 10 elixir):
a drop > 0.5 elixir between consecutive frames = a play on this player's side. `deploys.jsonl` was
absent under `/tmp/cra-daily/runs/frames/*/`, so the elixir-drop proxy is used.

Baseline fact: a play replaces exactly one hand slot, so a **correct** reader is expected to change
**1 of 4 = 25%** of tiles across a play edge, and 0% across a no-play edge.

### n = 8 (74 play edges / 867 = 9%)

| rep | at play | away from play |
|---|---|---|
| pixels  | 40.5% | 21.4% |
| matcher | 23.6% | 19.3% |
| embed   | 12.5% | 10.3% |

### n = 12 (107 play edges / 1300 = 8%)

| rep | at play | away from play |
|---|---|---|
| pixels  | 40.4% | 22.6% |
| matcher | 23.6% | 19.7% |
| embed   | 13.1% | 10.5% |

Reading against the 25% / 0% baseline:

- **matcher** at play (≈23.6%) matches the one-slot-changes expectation almost exactly; its problem
  is away from plays (≈19.7% instead of 0%).
- **pixels** over-flips everywhere (40% at play > 25%, 22% away ≫ 0%).
- **embed** is the most stable away from plays (≈10.5%) but at plays it flips only **≈13% — roughly
  half of the 25% that genuine hand changes require**, i.e. it under-detects real hand changes at
  plays rather than over-flipping. Its headline advantage is therefore concentrated *away* from
  plays; at play edges matcher is closer to physically correct than embed.

So the aggregate "embed beats matcher by ~9 pp" is real, but the split shows the 9 pp comes from
stability between plays, while at play events embed misses about half the churn that actually
occurs and matcher tracks it more faithfully. The embed<matcher flip-rate gap is not uniform across
the two regimes.

---

## 4. Runtime per clip (what a full-block eval costs)

Timed on this machine, per clip (decode + per-tile inference), 1 fps:

| run | total | per clip | median clip | range | decode share |
|---|---|---|---|---|---|
| harness n=8  | 65.1 s | 8.13 s | 9.97 s | 0.55–13.46 s | 96% |
| harness n=12 | 102.9 s | 8.57 s | 9.16 s | 0.60–14.94 s | 96% |
| original n=12 | 110 s | 9.2 s | — | — | — |

Decode (ffmpeg, one process per frame at 1 fps) is ~96% of the cost; encoder inference is negligible
(~0.3 s/clip). Cost is ~8.5 s/clip, essentially linear in clip count. Full corpus (919 clips in
`~/.hermes/cra/videos`) ≈ **2.3–2.5 hours** wall-clock at 1 clip/s-equivalent, dominated by decode.

---

### Numbers-only summary

- embed < matcher < pixels at n=4/8/12; harness matches the original tool exactly.
- matcher−embed ≈ +9.2 to +9.5 pp, 95% CI ≈ [+7.1, +11.5] pp — excludes zero, claim holds.
- Play split: matcher ≈25% at play (as expected), embed ≈13% at play (≈half the required churn),
  embed stays best only away from plays (~10.5% vs matcher ~19.7%).
- ~8.5 s/clip, decode-bound; full 919-clip corpus ≈ 2.3–2.5 h.
