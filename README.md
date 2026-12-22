# Advent of Code Evals

Two-phase LLM evaluation archive on Advent of Code puzzles, comparing **Gemini 4 Neon** (`antigravity`, `thought_level: medium | high | xhigh`), **Claude Opus 5.5** (`claudeAgent`, `effort: medium | high | xhigh`), **Claude Opus 5.6** (`claudeAgent`, `effort: medium | high | xhigh`), and **GPT-6.3 Astra** (`codex`, `reasoningEffort: medium | high | xhigh`).

## Methodology

Each day runs in two isolated phases via a shared coordinator that owns all Advent of Code HTTP requests:

1. **Phase 1 (`initial.py`)** – each `(model, effort)` run solves Part 1 from `problem_part1.txt` and `input.txt`, then extends its own `initial.py` for Part 2 once Part 1 is verified.
2. **Phase 2 (`refactored.py`)** – a fresh delegate per `(model, effort)` run reads `problem.txt`, `input.txt`, and its own `initial.py`, refactoring for clarity, readability, and performance without modifying `initial.py`.

Every script lives under `<year>/day_<dd>/<model>/<effort>/`, exposes `part_one(text: str)` and `part_two(text: str)`, and is verified and timed centrally in a fresh subprocess, with metrics keyed by model and effort in `results.json`.

Each part gets 1 unmeasured warmup call and then 20 timed calls, each against a freshly executed module so `functools.cache` and other module-level state start cold. `results.json` records the median (`runtime_ms`) with an exact distribution-free 95% confidence interval from binomial order statistics (`ci95_ms`), plus the mean (`mean_ms`) and minimum (`min_ms`). Slow solutions are capped at 3 timed runs when the first takes over 500 ms, and timing stops immediately after any call exceeding 2 s (promoting a slow warmup call to the sole sample). The orchestration skill and helper runner live in [.agents/skills/aoc-bench/](.agents/skills/aoc-bench/SKILL.md).

## Setup

The repository is a [uv](https://docs.astral.sh/uv/) project pinned to Python 3.15 (`.python-version`). Solutions and the helper runner are stdlib-only; the `dev` group provides Ruff, Pyrefly, and pytest.

```bash
uv sync
uv run python .agents/skills/aoc-bench/scripts/aoc.py eval \
  --script 2026/day_01/claude_opus_5_5/high/initial.py \
  --input 2026/day_01/input.txt
```

Run the helper through `uv run` so solutions execute under Python 3.15 and hygiene metrics use the locked Ruff version.

To re-benchmark every recorded script for a year under the current harness (preserving provider, wall time, attempts, notes, and verified answers), run `uv run python .agents/skills/aoc-bench/scripts/aoc.py retime --year 2026`; add `--day <D>` to retime a single day. To regenerate the summary tables below from `results.json`, run `uv run python .agents/skills/aoc-bench/scripts/aoc.py summary --year 2026 --write`.

## 2026 Summary

### Aggregate Leaderboard

| Model | Effort | 1st-Try Pass | Refactored Geomean | Refactored Sum | Total Wall (Init + Ref) | Refactored LOC |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Claude Opus 5.5 | `medium` | 23/23 | 7.51 ms | 1107.1 ms | 41.4m (26.8m + 14.6m) | 1,337 |
| Claude Opus 5.5 | `high` | 23/23 | 4.85 ms | 555.1 ms | 45.9m (24.1m + 21.8m) | 1,388 |
| Claude Opus 5.5 | `xhigh` | 23/23 | 3.24 ms | 486.2 ms | 96.1m (48.8m + 47.3m) | 1,523 |
| Claude Opus 5.6 | `medium` | 23/23 | 3.34 ms | 280.5 ms | 50.3m (36.0m + 14.3m) | 1,295 |
| Claude Opus 5.6 | `high` | 23/23 | 3.20 ms | 370.9 ms | 42.8m (21.0m + 21.9m) | 1,256 |
| Claude Opus 5.6 | `xhigh` | 23/23 | 2.66 ms | 260.5 ms | 65.9m (30.6m + 35.3m) | 1,198 |
| Gemini 4 Neon | `medium` | 23/23 | 1.80 ms | 193.8 ms | 97.5m (57.0m + 40.6m) | 2,812 |
| Gemini 4 Neon | `high` | 23/23 | 1.24 ms | 88.42 ms | 267.8m (130.8m + 137.0m) | 3,643 |
| Gemini 4 Neon | `xhigh` | 23/23 | 0.94 ms | 73.95 ms | 310.7m (133.2m + 177.5m) | 4,122 |
| GPT-6.3 Astra | `medium` | 23/23 | 2.29 ms | 326.5 ms | 37.0m (20.9m + 16.1m) | 799 |
| GPT-6.3 Astra | `high` | 23/23 | 1.86 ms | 194.4 ms | 80.9m (39.5m + 41.3m) | 970 |
| GPT-6.3 Astra | `xhigh` | 23/23 | 1.91 ms | 296.9 ms | 121.7m (57.0m + 64.7m) | 924 |

### Per-Day Refactored Runtime

Bold marks the fastest verified run on each day and any run whose summed per-part 95% CI bounds overlap it.

| Day | Opus 5.5 `medium` | Opus 5.5 `high` | Opus 5.5 `xhigh` | Opus 5.6 `medium` | Opus 5.6 `high` | Opus 5.6 `xhigh` | Gemini `medium` | Gemini `high` | Gemini `xhigh` | Astra `medium` | Astra `high` | Astra `xhigh` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 01 | **0.17 ms** | 0.25 ms | 0.19 ms | 0.19 ms | 0.18 ms | 0.19 ms | 0.18 ms | **0.17 ms** | **0.17 ms** | 0.18 ms | 0.18 ms | 0.18 ms |
| 02 | 0.047 ms | 0.048 ms | 0.018 ms | 0.023 ms | 0.057 ms | 0.032 ms | 0.023 ms | **0.011 ms** | 0.012 ms | 0.021 ms | 0.021 ms | 0.021 ms |
| 03 | 41.59 ms | 12.57 ms | 12.76 ms | 13.06 ms | 13.74 ms | 13.69 ms | 12.63 ms | 6.67 ms | **2.35 ms** | 12.67 ms | 8.71 ms | 12.20 ms |
| 04 | 4.94 ms | 3.44 ms | 2.85 ms | 2.76 ms | 4.58 ms | 5.34 ms | 3.06 ms | 1.51 ms | **1.15 ms** | 4.21 ms | 1.60 ms | 1.46 ms |
| 05 | 5.69 ms | 4.58 ms | 4.78 ms | 6.41 ms | 5.65 ms | 8.09 ms | 3.39 ms | 2.17 ms | **2.06 ms** | 4.91 ms | 4.65 ms | 4.27 ms |
| 06 | 2.63 ms | 2.24 ms | 1.97 ms | 3.29 ms | 3.99 ms | 4.06 ms | 1.64 ms | 1.96 ms | **1.30 ms** | 2.14 ms | 2.13 ms | 2.04 ms |
| 07 | 33.73 ms | 35.69 ms | 2.34 ms | 3.54 ms | 4.35 ms | 3.31 ms | 1.74 ms | 2.34 ms | **1.29 ms** | 2.08 ms | 2.49 ms | 1.64 ms |
| 08 | 0.021 ms | 0.018 ms | 0.017 ms | 0.018 ms | 0.018 ms | 0.019 ms | 0.017 ms | 0.011 ms | **0.008 ms** | 0.010 ms | 0.011 ms | **0.007 ms** |
| 09 | 148.0 ms | 53.63 ms | 36.34 ms | 30.05 ms | 50.44 ms | 39.65 ms | 18.40 ms | 13.79 ms | **11.74 ms** | 18.27 ms | 22.68 ms | 25.20 ms |
| 10 | 307.5 ms | 225.7 ms | 232.8 ms | 120.4 ms | 216.3 ms | 171.4 ms | 41.21 ms | 47.44 ms | **35.90 ms** | 199.3 ms | 84.64 ms | 160.0 ms |
| 11 | 81.85 ms | 21.19 ms | 19.14 ms | 45.14 ms | 1.30 ms | 1.49 ms | 0.51 ms | 0.82 ms | **0.42 ms** | 1.60 ms | 0.92 ms | 0.92 ms |
| 12 | 481.0 ms | 195.8 ms | 173.0 ms | 55.64 ms | 70.39 ms | 13.27 ms | 111.0 ms | **11.52 ms** | 17.55 ms | 81.14 ms | 66.40 ms | 88.95 ms |

<details>
<summary>Detailed Per-Day Metrics</summary>

Ref Bounds sums each part's exact 95% median CI endpoints (conservative bound on P1 + P2).

| Day | Model | Effort | Init (ms) | Ref (ms) | Ref Bounds (ms) | Speedup | LOC (Init -> Ref) | Wall (Init / Ref) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 01 | Claude Opus 5.5 | `medium` | 0.22 | 0.17 | [0.167, 0.173] | 1.27x | 25 -> 33 | 54s / 25s |
| 01 | Claude Opus 5.5 | `high` | 0.22 | 0.25 | [0.243, 0.252] | 0.89x | 53 -> 55 | 30s / 29s |
| 01 | Claude Opus 5.5 | `xhigh` | 0.23 | 0.19 | [0.186, 0.191] | 1.21x | 57 -> 56 | 1m 12s / 1m 08s |
| 01 | Claude Opus 5.6 | `medium` | 0.18 | 0.19 | [0.185, 0.187] | 0.95x | 23 -> 26 | 53s / 45s |
| 01 | Claude Opus 5.6 | `high` | 0.19 | 0.18 | [0.182, 0.188] | 1.02x | 23 -> 29 | 50s / 1m 01s |
| 01 | Claude Opus 5.6 | `xhigh` | 0.19 | 0.19 | [0.184, 0.193] | 0.99x | 30 -> 37 | 1m 19s / 1m 10s |
| 01 | Gemini 4 Neon | `medium` | 0.20 | 0.18 | [0.176, 0.185] | 1.13x | 58 -> 58 | 2m 47s / 1m 35s |
| 01 | Gemini 4 Neon | `high` | 0.24 | 0.17 | [0.169, 0.185] | 1.39x | 46 -> 75 | 3m 58s / 2m 09s |
| 01 | Gemini 4 Neon | `xhigh` | 0.21 | 0.17 | [0.169, 0.175] | 1.23x | 48 -> 80 | 5m 32s / 5m 54s |
| 01 | GPT-6.3 Astra | `medium` | 0.19 | 0.18 | [0.177, 0.181] | 1.04x | 14 -> 15 | 56s / 42s |
| 01 | GPT-6.3 Astra | `high` | 0.18 | 0.18 | [0.182, 0.185] | 1.01x | 22 -> 43 | 1m 19s / 1m 05s |
| 01 | GPT-6.3 Astra | `xhigh` | 0.17 | 0.18 | [0.180, 0.185] | 0.94x | 24 -> 31 | 1m 07s / 1m 21s |
| 02 | Claude Opus 5.5 | `medium` | 0.11 | 0.047 | [0.0469, 0.0477] | 2.38x | 50 -> 59 | 39s / 30s |
| 02 | Claude Opus 5.5 | `high` | 0.11 | 0.048 | [0.0473, 0.0482] | 2.30x | 49 -> 67 | 44s / 38s |
| 02 | Claude Opus 5.5 | `xhigh` | 0.11 | 0.018 | [0.0181, 0.0191] | 6.25x | 70 -> 65 | 1m 42s / 1m 42s |
| 02 | Claude Opus 5.6 | `medium` | 0.13 | 0.023 | [0.0229, 0.0239] | 5.74x | 30 -> 44 | 45s / 36s |
| 02 | Claude Opus 5.6 | `high` | 0.14 | 0.057 | [0.0572, 0.0584] | 2.44x | 31 -> 36 | 1m 01s / 41s |
| 02 | Claude Opus 5.6 | `xhigh` | 0.22 | 0.032 | [0.0310, 0.0329] | 6.85x | 49 -> 56 | 1m 32s / 58s |
| 02 | Gemini 4 Neon | `medium` | 0.048 | 0.023 | [0.0224, 0.0228] | 2.12x | 58 -> 70 | 2m 28s / 2m 08s |
| 02 | Gemini 4 Neon | `high` | 0.055 | 0.011 | [0.0109, 0.0112] | 4.98x | 68 -> 72 | 7m 00s / 5m 23s |
| 02 | Gemini 4 Neon | `xhigh` | 0.060 | 0.012 | [0.0116, 0.0120] | 5.22x | 84 -> 113 | 7m 02s / 11m 03s |
| 02 | GPT-6.3 Astra | `medium` | 0.075 | 0.021 | [0.0214, 0.0217] | 3.51x | 26 -> 36 | 1m 09s / 29s |
| 02 | GPT-6.3 Astra | `high` | 0.077 | 0.021 | [0.0205, 0.0223] | 3.68x | 30 -> 38 | 1m 08s / 19s |
| 02 | GPT-6.3 Astra | `xhigh` | 0.071 | 0.021 | [0.0210, 0.0216] | 3.34x | 35 -> 38 | 1m 42s / 1m 05s |
| 03 | Claude Opus 5.5 | `medium` | 66.92 | 41.59 | [41.45, 41.79] | 1.61x | 62 -> 78 | 54s / 41s |
| 03 | Claude Opus 5.5 | `high` | 30.84 | 12.57 | [12.55, 12.78] | 2.45x | 64 -> 68 | 1m 05s / 54s |
| 03 | Claude Opus 5.5 | `xhigh` | 67.51 | 12.76 | [12.73, 12.94] | 5.29x | 65 -> 79 | 2m 39s / 1m 59s |
| 03 | Claude Opus 5.6 | `medium` | 44.33 | 13.06 | [12.88, 13.38] | 3.39x | 44 -> 59 | 55s / 55s |
| 03 | Claude Opus 5.6 | `high` | 38.81 | 13.74 | [13.62, 13.92] | 2.82x | 61 -> 83 | 1m 06s / 44s |
| 03 | Claude Opus 5.6 | `xhigh` | 44.43 | 13.69 | [13.51, 13.84] | 3.25x | 57 -> 59 | 1m 35s / 3m 01s |
| 03 | Gemini 4 Neon | `medium` | 39.01 | 12.63 | [12.47, 12.92] | 3.09x | 84 -> 102 | 3m 26s / 2m 59s |
| 03 | Gemini 4 Neon | `high` | 43.48 | 6.67 | [6.66, 6.68] | 6.52x | 85 -> 167 | 5m 43s / 8m 11s |
| 03 | Gemini 4 Neon | `xhigh` | 32.30 | 2.35 | [2.31, 2.37] | 13.7x | 109 -> 250 | 4m 03s / 11m 39s |
| 03 | GPT-6.3 Astra | `medium` | 57.42 | 12.67 | [12.59, 12.84] | 4.53x | 42 -> 49 | 58s / 45s |
| 03 | GPT-6.3 Astra | `high` | 13.20 | 8.71 | [8.69, 8.74] | 1.51x | 60 -> 72 | 1m 12s / 7m 13s |
| 03 | GPT-6.3 Astra | `xhigh` | 57.83 | 12.20 | [12.11, 12.31] | 4.74x | 58 -> 67 | 1m 55s / 2m 10s |
| 04 | Claude Opus 5.5 | `medium` | 28.71 | 4.94 | [4.86, 4.97] | 5.82x | 35 -> 39 | 46s / 2m 03s |
| 04 | Claude Opus 5.5 | `high` | 126.3 | 3.44 | [3.38, 3.48] | 36.7x | 86 -> 47 | 1m 14s / 1m 13s |
| 04 | Claude Opus 5.5 | `xhigh` | 4.87 | 2.85 | [2.62, 3.06] | 1.71x | 46 -> 69 | 2m 34s / 3m 16s |
| 04 | Claude Opus 5.6 | `medium` | 4.29 | 2.76 | [2.75, 2.80] | 1.55x | 31 -> 40 | 42s / 38s |
| 04 | Claude Opus 5.6 | `high` | 4.90 | 4.58 | [4.55, 4.85] | 1.07x | 35 -> 43 | 1m 01s / 52s |
| 04 | Claude Opus 5.6 | `xhigh` | 5.71 | 5.34 | [4.82, 6.06] | 1.07x | 42 -> 41 | 1m 23s / 2m 52s |
| 04 | Gemini 4 Neon | `medium` | 19.30 | 3.06 | [3.04, 3.11] | 6.30x | 69 -> 76 | 3m 35s / 2m 17s |
| 04 | Gemini 4 Neon | `high` | 17.83 | 1.51 | [1.49, 1.54] | 11.8x | 67 -> 146 | 2m 48s / 8m 04s |
| 04 | Gemini 4 Neon | `xhigh` | 2.01 | 1.15 | [1.14, 1.17] | 1.75x | 81 -> 272 | 8m 04s / 19m 01s |
| 04 | GPT-6.3 Astra | `medium` | 16.04 | 4.21 | [4.16, 4.32] | 3.81x | 21 -> 34 | 1m 02s / 53s |
| 04 | GPT-6.3 Astra | `high` | 5.62 | 1.60 | [1.59, 1.62] | 3.51x | 38 -> 47 | 1m 23s / 4m 42s |
| 04 | GPT-6.3 Astra | `xhigh` | 4.30 | 1.46 | [1.44, 1.48] | 2.95x | 23 -> 45 | 1m 55s / 7m 13s |
| 05 | Claude Opus 5.5 | `medium` | 6.31 | 5.69 | [5.61, 5.72] | 1.11x | 68 -> 80 | 42s / 31s |
| 05 | Claude Opus 5.5 | `high` | 6.08 | 4.58 | [4.55, 4.62] | 1.33x | 83 -> 87 | 48s / 31s |
| 05 | Claude Opus 5.5 | `xhigh` | 8.48 | 4.78 | [4.71, 4.82] | 1.77x | 95 -> 107 | 1m 48s / 2m 42s |
| 05 | Claude Opus 5.6 | `medium` | 8.47 | 6.41 | [6.33, 6.66] | 1.32x | 57 -> 73 | 55s / 54s |
| 05 | Claude Opus 5.6 | `high` | 8.68 | 5.65 | [5.61, 5.72] | 1.54x | 77 -> 93 | 1m 00s / 56s |
| 05 | Claude Opus 5.6 | `xhigh` | 11.64 | 8.09 | [7.91, 8.23] | 1.44x | 93 -> 81 | 1m 31s / 1m 00s |
| 05 | Gemini 4 Neon | `medium` | 5.95 | 3.39 | [3.32, 3.43] | 1.76x | 164 -> 266 | 2m 57s / 3m 47s |
| 05 | Gemini 4 Neon | `high` | 5.60 | 2.17 | [2.16, 2.19] | 2.58x | 124 -> 251 | 3m 07s / 7m 14s |
| 05 | Gemini 4 Neon | `xhigh` | 4.82 | 2.06 | [2.05, 2.09] | 2.34x | 153 -> 333 | 8m 28s / 17m 56s |
| 05 | GPT-6.3 Astra | `medium` | 8.27 | 4.91 | [4.86, 4.94] | 1.69x | 49 -> 58 | 1m 18s / 39s |
| 05 | GPT-6.3 Astra | `high` | 8.51 | 4.65 | [4.64, 4.68] | 1.83x | 53 -> 65 | 6m 28s / 45s |
| 05 | GPT-6.3 Astra | `xhigh` | 8.54 | 4.27 | [4.22, 4.60] | 2.00x | 49 -> 63 | 4m 27s / 6m 33s |
| 06 | Claude Opus 5.5 | `medium` | 3.39 | 2.63 | [2.48, 3.01] | 1.29x | 102 -> 106 | 1m 04s / 2m 03s |
| 06 | Claude Opus 5.5 | `high` | 3.39 | 2.24 | [2.19, 2.33] | 1.51x | 126 -> 104 | 1m 14s / 1m 02s |
| 06 | Claude Opus 5.5 | `xhigh` | 3.46 | 1.97 | [1.92, 2.06] | 1.76x | 135 -> 128 | 1m 45s / 2m 04s |
| 06 | Claude Opus 5.6 | `medium` | 3.72 | 3.29 | [3.19, 3.47] | 1.13x | 110 -> 124 | 1m 10s / 32s |
| 06 | Claude Opus 5.6 | `high` | 5.39 | 3.99 | [3.86, 4.13] | 1.35x | 117 -> 119 | 1m 04s / 58s |
| 06 | Claude Opus 5.6 | `xhigh` | 5.78 | 4.06 | [3.76, 4.23] | 1.42x | 117 -> 101 | 1m 44s / 1m 52s |
| 06 | Gemini 4 Neon | `medium` | 4.14 | 1.64 | [1.63, 1.73] | 2.52x | 186 -> 240 | 2m 53s / 2m 23s |
| 06 | Gemini 4 Neon | `high` | 11.06 | 1.96 | [1.90, 2.11] | 5.64x | 270 -> 306 | 11m 31s / 6m 18s |
| 06 | Gemini 4 Neon | `xhigh` | 3.07 | 1.30 | [1.26, 1.33] | 2.36x | 244 -> 278 | 8m 55s / 9m 33s |
| 06 | GPT-6.3 Astra | `medium` | 3.00 | 2.14 | [2.11, 2.19] | 1.40x | 79 -> 79 | 1m 21s / 56s |
| 06 | GPT-6.3 Astra | `high` | 3.11 | 2.13 | [2.09, 2.20] | 1.46x | 76 -> 75 | 2m 08s / 1m 19s |
| 06 | GPT-6.3 Astra | `xhigh` | 2.88 | 2.04 | [2.00, 2.10] | 1.41x | 78 -> 81 | 2m 35s / 2m 18s |
| 07 | Claude Opus 5.5 | `medium` | 18.23 | 33.73 | [33.59, 33.96] | 0.54x | 143 -> 103 | 2m 49s / 52s |
| 07 | Claude Opus 5.5 | `high` | 26.39 | 35.69 | [35.39, 36.55] | 0.74x | 151 -> 117 | 1m 50s / 1m 17s |
| 07 | Claude Opus 5.5 | `xhigh` | 7.39 | 2.34 | [2.32, 2.39] | 3.16x | 206 -> 205 | 4m 21s / 10m 12s |
| 07 | Claude Opus 5.6 | `medium` | 6.46 | 3.54 | [3.50, 3.61] | 1.83x | 151 -> 135 | 2m 26s / 58s |
| 07 | Claude Opus 5.6 | `high` | 18.90 | 4.35 | [4.29, 4.43] | 4.35x | 143 -> 128 | 2m 13s / 1m 15s |
| 07 | Claude Opus 5.6 | `xhigh` | 34.20 | 3.31 | [3.25, 3.41] | 10.3x | 120 -> 114 | 2m 57s / 4m 12s |
| 07 | Gemini 4 Neon | `medium` | 11.78 | 1.74 | [1.67, 2.00] | 6.77x | 282 -> 314 | 4m 26s / 4m 15s |
| 07 | Gemini 4 Neon | `high` | 8.85 | 2.34 | [2.30, 2.47] | 3.78x | 251 -> 342 | 54m 43s / 31m 46s |
| 07 | Gemini 4 Neon | `xhigh` | 5.82 | 1.29 | [1.27, 1.33] | 4.52x | 257 -> 285 | 16m 14s / 15m 25s |
| 07 | GPT-6.3 Astra | `medium` | 8.27 | 2.08 | [2.06, 2.16] | 3.97x | 86 -> 109 | 6m 48s / 6m 07s |
| 07 | GPT-6.3 Astra | `high` | 11.83 | 2.49 | [2.45, 2.58] | 4.75x | 81 -> 83 | 2m 22s / 7m 24s |
| 07 | GPT-6.3 Astra | `xhigh` | 7.48 | 1.64 | [1.62, 1.66] | 4.56x | 63 -> 77 | 3m 11s / 2m 44s |
| 08 | Claude Opus 5.5 | `medium` | 0.026 | 0.021 | [0.0212, 0.0218] | 1.21x | 62 -> 64 | 2m 01s / 29s |
| 08 | Claude Opus 5.5 | `high` | 0.025 | 0.018 | [0.0177, 0.0189] | 1.37x | 63 -> 65 | 2m 58s / 5m 44s |
| 08 | Claude Opus 5.5 | `xhigh` | 0.031 | 0.017 | [0.0170, 0.0179] | 1.77x | 74 -> 71 | 3m 58s / 3m 40s |
| 08 | Claude Opus 5.6 | `medium` | 0.018 | 0.018 | [0.0179, 0.0186] | 0.98x | 60 -> 60 | 3m 53s / 43s |
| 08 | Claude Opus 5.6 | `high` | 0.019 | 0.018 | [0.0175, 0.0180] | 1.09x | 57 -> 52 | 51s / 3m 04s |
| 08 | Claude Opus 5.6 | `xhigh` | 0.018 | 0.019 | [0.0192, 0.0211] | 0.94x | 64 -> 61 | 1m 30s / 37s |
| 08 | Gemini 4 Neon | `medium` | 0.030 | 0.017 | [0.0165, 0.0186] | 1.71x | 102 -> 101 | 6m 53s / 3m 23s |
| 08 | Gemini 4 Neon | `high` | 0.019 | 0.011 | [0.0109, 0.0127] | 1.62x | 117 -> 188 | 7m 25s / 9m 01s |
| 08 | Gemini 4 Neon | `xhigh` | 0.018 | 0.008 | [0.0076, 0.0085] | 2.28x | 143 -> 172 | 8m 40s / 7m 43s |
| 08 | GPT-6.3 Astra | `medium` | 0.017 | 0.010 | [0.0095, 0.0101] | 1.72x | 31 -> 42 | 54s / 43s |
| 08 | GPT-6.3 Astra | `high` | 0.018 | 0.011 | [0.0091, 0.0154] | 1.62x | 33 -> 50 | 6m 20s / 1m 17s |
| 08 | GPT-6.3 Astra | `xhigh` | 0.017 | 0.007 | [0.0073, 0.0080] | 2.31x | 42 -> 54 | 2m 25s / 7m 26s |
| 09 | Claude Opus 5.5 | `medium` | 181.7 | 148.0 | [147.2, 149.1] | 1.23x | 233 -> 276 | 1m 24s / 2m 22s |
| 09 | Claude Opus 5.5 | `high` | 164.9 | 53.63 | [53.35, 53.99] | 3.08x | 263 -> 266 | 1m 55s / 2m 00s |
| 09 | Claude Opus 5.5 | `xhigh` | 70.21 | 36.34 | [35.74, 36.69] | 1.93x | 323 -> 231 | 3m 09s / 5m 34s |
| 09 | Claude Opus 5.6 | `medium` | 90.20 | 30.05 | [29.82, 30.19] | 3.00x | 260 -> 195 | 2m 01s / 1m 30s |
| 09 | Claude Opus 5.6 | `high` | 261.4 | 50.44 | [49.67, 51.72] | 5.18x | 305 -> 212 | 2m 59s / 1m 54s |
| 09 | Claude Opus 5.6 | `xhigh` | 240.8 | 39.65 | [39.15, 40.33] | 6.07x | 259 -> 179 | 4m 54s / 2m 25s |
| 09 | Gemini 4 Neon | `medium` | 38.27 | 18.40 | [18.34, 18.48] | 2.08x | 258 -> 424 | 8m 58s / 4m 37s |
| 09 | Gemini 4 Neon | `high` | 26.17 | 13.79 | [13.74, 13.89] | 1.90x | 533 -> 548 | 8m 08s / 16m 04s |
| 09 | Gemini 4 Neon | `xhigh` | 36.04 | 11.74 | [11.67, 11.84] | 3.07x | 388 -> 563 | 24m 47s / 25m 31s |
| 09 | GPT-6.3 Astra | `medium` | 36.29 | 18.27 | [18.11, 18.36] | 1.99x | 139 -> 115 | 1m 42s / 57s |
| 09 | GPT-6.3 Astra | `high` | 37.14 | 22.68 | [22.61, 22.75] | 1.64x | 112 -> 120 | 2m 53s / 2m 11s |
| 09 | GPT-6.3 Astra | `xhigh` | 94.65 | 25.20 | [25.13, 25.29] | 3.76x | 98 -> 111 | 5m 00s / 12m 01s |
| 10 | Claude Opus 5.5 | `medium` | 439.9 | 307.5 | [306.4, 308.0] | 1.43x | 164 -> 188 | 5m 17s / 2m 17s |
| 10 | Claude Opus 5.5 | `high` | 436.3 | 225.7 | [224.6, 226.8] | 1.93x | 266 -> 215 | 5m 29s / 4m 24s |
| 10 | Claude Opus 5.5 | `xhigh` | 388.2 | 232.8 | [226.4, 240.0] | 1.67x | 332 -> 206 | 14m 57s / 7m 44s |
| 10 | Claude Opus 5.6 | `medium` | 287.9 | 120.4 | [119.8, 120.9] | 2.39x | 256 -> 235 | 16m 28s / 1m 59s |
| 10 | Claude Opus 5.6 | `high` | 318.4 | 216.3 | [212.0, 220.3] | 1.47x | 206 -> 126 | 5m 27s / 4m 08s |
| 10 | Claude Opus 5.6 | `xhigh` | 377.1 | 171.4 | [165.2, 183.0] | 2.20x | 169 -> 137 | 4m 34s / 5m 11s |
| 10 | Gemini 4 Neon | `medium` | 294.8 | 41.21 | [41.12, 41.37] | 7.15x | 336 -> 564 | 8m 22s / 6m 57s |
| 10 | Gemini 4 Neon | `high` | 228.5 | 47.44 | [47.22, 47.72] | 4.82x | 456 -> 754 | 8m 03s / 18m 41s |
| 10 | Gemini 4 Neon | `xhigh` | 284.9 | 35.90 | [35.77, 35.98] | 7.94x | 622 -> 811 | 16m 30s / 28m 52s |
| 10 | GPT-6.3 Astra | `medium` | 338.9 | 199.3 | [198.1, 201.5] | 1.70x | 76 -> 89 | 1m 45s / 1m 07s |
| 10 | GPT-6.3 Astra | `high` | 374.2 | 84.64 | [84.28, 85.33] | 4.42x | 99 -> 168 | 2m 35s / 5m 28s |
| 10 | GPT-6.3 Astra | `xhigh` | 851.6 | 160.0 | [159.0, 163.2] | 5.32x | 120 -> 142 | 14m 55s / 10m 48s |
| 11 | Claude Opus 5.5 | `medium` | 64.15 | 81.85 | [81.66, 82.17] | 0.78x | 95 -> 100 | 6m 21s / 48s |
| 11 | Claude Opus 5.5 | `high` | 104.2 | 21.19 | [19.96, 22.00] | 4.92x | 100 -> 112 | 3m 55s / 1m 59s |
| 11 | Claude Opus 5.5 | `xhigh` | 90.43 | 19.14 | [19.01, 19.28] | 4.73x | 141 -> 131 | 5m 34s / 3m 49s |
| 11 | Claude Opus 5.6 | `medium` | 99.51 | 45.14 | [45.07, 45.25] | 2.20x | 107 -> 107 | 3m 17s / 3m 05s |
| 11 | Claude Opus 5.6 | `high` | 10.15 | 1.30 | [1.29, 1.32] | 7.78x | 145 -> 120 | 1m 39s / 2m 31s |
| 11 | Claude Opus 5.6 | `xhigh` | 1.96 | 1.49 | [1.45, 1.51] | 1.32x | 133 -> 125 | 3m 44s / 5m 59s |
| 11 | Gemini 4 Neon | `medium` | 65.98 | 0.51 | [0.495, 0.536] | 130.0x | 251 -> 385 | 4m 12s / 3m 58s |
| 11 | Gemini 4 Neon | `high` | 25.55 | 0.82 | [0.799, 0.851] | 31.0x | 233 -> 244 | 10m 37s / 11m 34s |
| 11 | Gemini 4 Neon | `xhigh` | 1.14 | 0.42 | [0.419, 0.437] | 2.69x | 285 -> 354 | 13m 51s / 10m 32s |
| 11 | GPT-6.3 Astra | `medium` | 2.28 | 1.60 | [1.58, 1.61] | 1.43x | 68 -> 62 | 1m 27s / 1m 10s |
| 11 | GPT-6.3 Astra | `high` | 1.96 | 0.92 | [0.915, 0.928] | 2.13x | 65 -> 80 | 7m 03s / 6m 54s |
| 11 | GPT-6.3 Astra | `xhigh` | 3.14 | 0.92 | [0.912, 0.930] | 3.43x | 64 -> 76 | 10m 16s / 2m 31s |
| 12 | Claude Opus 5.5 | `medium` | 704.9 | 481.0 | [480.5, 481.8] | 1.47x | 151 -> 211 | 3m 57s / 1m 34s |
| 12 | Claude Opus 5.5 | `high` | 269.0 | 195.8 | [194.6, 197.4] | 1.37x | 166 -> 185 | 2m 22s / 1m 36s |
| 12 | Claude Opus 5.5 | `xhigh` | 198.6 | 173.0 | [172.3, 174.5] | 1.15x | 183 -> 175 | 5m 08s / 3m 27s |
| 12 | Claude Opus 5.6 | `medium` | 86.02 | 55.64 | [55.37, 55.87] | 1.55x | 150 -> 197 | 2m 35s / 1m 41s |
| 12 | Claude Opus 5.6 | `high` | 129.9 | 70.39 | [69.70, 72.15] | 1.85x | 174 -> 215 | 1m 47s / 3m 48s |
| 12 | Claude Opus 5.6 | `xhigh` | 221.5 | 13.27 | [13.20, 13.35] | 16.7x | 174 -> 207 | 3m 53s / 6m 00s |
| 12 | Gemini 4 Neon | `medium` | 262.0 | 111.0 | [110.5, 111.7] | 2.36x | 147 -> 212 | 6m 02s / 2m 15s |
| 12 | Gemini 4 Neon | `high` | 164.4 | 11.52 | [11.40, 11.61] | 14.3x | 285 -> 550 | 7m 46s / 12m 33s |
| 12 | Gemini 4 Neon | `xhigh` | 173.7 | 17.55 | [17.50, 17.78] | 9.90x | 406 -> 611 | 11m 05s / 14m 21s |
| 12 | GPT-6.3 Astra | `medium` | 222.7 | 81.14 | [80.91, 81.61] | 2.74x | 93 -> 111 | 1m 34s / 1m 39s |
| 12 | GPT-6.3 Astra | `high` | 139.1 | 66.40 | [66.22, 66.83] | 2.09x | 85 -> 129 | 4m 41s / 2m 43s |
| 12 | GPT-6.3 Astra | `xhigh` | 213.0 | 88.95 | [88.80, 89.15] | 2.39x | 116 -> 139 | 7m 31s / 8m 31s |

</details>

## Refactoring Prompt Ablation: Maintainability vs Performance

In the standard Phase 2 benchmark, Gemini 4 Neon leads the leaderboard on runtime across all three effort tiers (`1.80 ms` / `1.24 ms` / `0.94 ms` geomean for `medium` / `high` / `xhigh`), at the cost of heavy verbosity (`2,812` / `3,643` / `4,122` LOC compared to `1,198`–`1,523` LOC for Claude Opus 5.5/5.6 and `799`–`970` LOC for GPT-6.3 Astra). Because Phase 2 asks models to refactor for 'clarity, readability, and performance', it was unclear whether Neon's expansion was driven by the `'performance'` instruction (encouraging bitboards, flat-array packing, and precomputed lookup tables) or by an underlying habit of over-engineering – and how the other model families respond to the same prompt swap.

### Setup

To isolate the effect of the prompt across both effort tiers and model families, we ran a single-variable ablation across all 12 days of 2026 on eight configurations (96 runs total): **Gemini 4 Neon (`medium`, `high`, and `xhigh`)**, **Claude Opus 5.5 (`high`)**, **Claude Opus 5.6 (`medium`, `high`, and `xhigh`)**, and **GPT-6.3 Astra (`high`)**:

- Swapped only one word in the Phase 2 prompt – refactoring each day's `initial.py` for **clarity, readability, and maintainability** instead of **clarity, readability, and performance**
- Isolated every fresh delegate to `problem.txt`, `input.txt`, and its own `<effort>/initial.py` (forbidding reads of `refactored.py`, `results.json`, or any sibling model or effort directory)
- Archived each delegate's output verbatim as `2026/day_<dd>/<model>/<effort>/maintainable.py` and recorded its benchmark metrics under `models["<model>"]["<effort>"]["maintainable"]` in each day's `results.json`

### Key Findings

**Every configuration regressed below `initial.py` on runtime when `'performance'` was removed, while the model families diverged sharply on code size, abstraction ceremony, and how extra thinking budget affects verbosity:**

| Model | Effort | Phase (12-Day Totals) | Total LOC | Code-Only | Docstrings | Comments | Funcs | Classes | `raise` | Geomean | Sum | Wall Time |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | `medium` | `initial.py` | 1,995 | 1,356 | 369 (18.5%) | 6 | 68 | 1 | 32 | 6.94 ms | 741.5 ms | 57.0m |
| Gemini 4 Neon | `medium` | `refactored.py` | 2,812 | 1,828 | 577 (20.5%) | 40 | 91 | 11 | 38 | 1.80 ms | 193.8 ms | 40.6m |
| Gemini 4 Neon | `medium` | **`maintainable.py`** | **2,523** | **1,408** | **703 (27.9%)** | **29** | **108** | **14** | **42** | **7.78 ms** | **947.8 ms** | **22.5m** |
| Gemini 4 Neon | `high` | `initial.py` | 2,535 | 1,545 | 677 (26.7%) | 24 | 68 | 2 | 38 | 6.10 ms | 531.7 ms | 130.8m |
| Gemini 4 Neon | `high` | `refactored.py` | 3,643 | 2,303 | 851 (23.4%) | 46 | 102 | 14 | 64 | 1.24 ms | 88.42 ms | 137.0m |
| Gemini 4 Neon | `high` | **`maintainable.py`** | **3,423** | **1,791** | **1,133 (33.1%)** | **31** | **126** | **23** | **69** | **8.41 ms** | **849.4 ms** | **54.3m** |
| Gemini 4 Neon | `xhigh` | `initial.py` | 2,820 | 1,682 | 744 (26.4%) | 22 | 86 | 6 | 56 | 3.43 ms | 544.1 ms | 133.2m |
| Gemini 4 Neon | `xhigh` | `refactored.py` | 4,122 | 2,526 | 1,028 (24.9%) | 42 | 142 | 12 | 66 | 0.94 ms | 73.95 ms | 177.5m |
| Gemini 4 Neon | `xhigh` | **`maintainable.py`** | **3,534** | **1,952** | **1,021 (28.9%)** | **32** | **153** | **31** | **63** | **4.85 ms** | **664.6 ms** | **79.2m** |
| Claude Opus 5.5 | `high` | `initial.py` | 1,470 | 1,064 | 202 (13.7%) | 17 | 64 | 1 | 19 | 10.81 ms | 1,167.8 ms | 24.1m |
| Claude Opus 5.5 | `high` | `refactored.py` | 1,388 | 853 | 298 (21.5%) | 32 | 68 | 4 | 12 | 4.85 ms | 555.1 ms | 21.8m |
| Claude Opus 5.5 | `high` | **`maintainable.py`** | **2,005** | **1,142** | **487 (24.3%)** | **30** | **119** | **14** | **18** | **11.99 ms** | **1,621.5 ms** | **20.3m** |
| Claude Opus 5.6 | `medium` | `initial.py` | 1,279 | 878 | 189 (14.8%) | 40 | 60 | 2 | 13 | 6.25 ms | 631.3 ms | 36.0m |
| Claude Opus 5.6 | `medium` | `refactored.py` | 1,295 | 785 | 240 (18.5%) | 62 | 70 | 5 | 10 | 3.34 ms | 280.5 ms | 14.3m |
| Claude Opus 5.6 | `medium` | **`maintainable.py`** | **1,641** | **959** | **347 (21.1%)** | **52** | **93** | **12** | **10** | **9.63 ms** | **1,004.1 ms** | **11.0m** |
| Claude Opus 5.6 | `high` | `initial.py` | 1,374 | 871 | 269 (19.6%) | 41 | 64 | 3 | 11 | 6.77 ms | 796.8 ms | 21.0m |
| Claude Opus 5.6 | `high` | `refactored.py` | 1,256 | 718 | 285 (22.7%) | 51 | 64 | 6 | 9 | 3.20 ms | 370.9 ms | 21.9m |
| Claude Opus 5.6 | `high` | **`maintainable.py`** | **1,583** | **890** | **364 (23.0%)** | **38** | **96** | **12** | **11** | **9.80 ms** | **1,548.2 ms** | **15.7m** |
| Claude Opus 5.6 | `xhigh` | `initial.py` | 1,307 | 748 | 300 (23.0%) | 46 | 68 | 2 | 17 | 7.13 ms | 943.5 ms | 30.6m |
| Claude Opus 5.6 | `xhigh` | `refactored.py` | 1,198 | 633 | 293 (24.5%) | 62 | 70 | 2 | 12 | 2.66 ms | 260.5 ms | 35.3m |
| Claude Opus 5.6 | `xhigh` | **`maintainable.py`** | **1,452** | **750** | **390 (26.9%)** | **50** | **86** | **8** | **15** | **8.54 ms** | **1,350.1 ms** | **20.5m** |
| GPT-6.3 Astra | `high` | `initial.py` | 754 | 510 | 69 (9.2%) | 29 | 48 | 0 | 6 | 4.10 ms | 594.9 ms | 39.5m |
| GPT-6.3 Astra | `high` | `refactored.py` | 970 | 632 | 109 (11.2%) | 48 | 51 | 1 | 8 | 1.86 ms | 194.4 ms | 41.3m |
| GPT-6.3 Astra | `high` | **`maintainable.py`** | **945** | **571** | **159 (16.8%)** | **28** | **57** | **4** | **7** | **4.71 ms** | **644.3 ms** | **31.6m** |

Seven patterns stand out across all 96 runs (all 96 solved 23/23 parts with 0 Ruff issues):

- **Gemini 4 Neon trades optimisation bloat for abstraction ceremony, scaling with `thought_level`** – executable code fell by a uniform 22.2%–23.0% from `refactored.py` across all three tiers (`1,828 -> 1,408` on `medium`, `2,303 -> 1,791` on `high`, `2,526 -> 1,952` on `xhigh`) as Neon abandoned bitboards and flat-array packing. Yet total LOC dipped only 6.0%–14.3% because classes surged to 14 / 23 / 31 (with `slots=True` on all 42 dataclasses and 3–5 enums), functions rose to 108 / 126 / 153, and docstrings climbed to 27.9%–33.1% of all lines. On Day 05, `medium` ([maintainable.py](2026/day_05/gemini_4_neon/medium/maintainable.py)) stayed restrained at 147 LOC with 0 classes, whereas `high` ([maintainable.py](2026/day_05/gemini_4_neon/high/maintainable.py), 236 LOC) and `xhigh` ([maintainable.py](2026/day_05/gemini_4_neon/xhigh/maintainable.py), 256 LOC) independently invented six frozen slotted dataclasses plus `assert_never` dispatch. At `high` effort, Neon `maintainable.py` (3,423 LOC) remains 1.71x Opus 5.5 `high` (2,005 LOC), 2.16x Opus 5.6 `high` (1,583 LOC), and 3.62x Astra `high` (945 LOC).
- **Claude Opus 5.5 (`high`) inverted direction and expanded 44.5% *more* under `'maintainability'` than under `'performance'`** – under `'performance'`, Opus 5.5 trimmed its `initial.py` code (`1,470 -> 1,388` LOC, `-5.6%`, cutting executable code by 19.8%). Under `'maintainability'`, it pivoted into textbook decomposition on 11 of 12 days relative to `initial.py` and 10 of 12 relative to `refactored.py` (`1,388 -> 2,005` LOC, `+44.5%`), growing executable code by 33.9% (`853 -> 1,142`), nearly doubling functions (`68 -> 119`, averaging just `11.5` lines each), tripling classes (`4 -> 14`, including 10 unslotted dataclasses and 2 enums), and expanding docstrings to 24.3%. Opus 5.5 `high` was also the only configuration to introduce Pyrefly errors on verbatim `maintainable.py` outputs (3 errors across Days 07 and 11, versus 0 across all 84 other ablation runs).
- **Claude Opus 5.6 (`medium`, `high`, and `xhigh`) kept Opus's direction while cutting bloat sharply and scaling *down* in verbosity as effort rises** – across all phases, Opus 5.6 delivered a major jump over Opus 5.5: on `refactored.py`, Opus 5.6 `medium` (`3.34 ms` geomean, `280.5 ms` sum, `1,295` LOC) beat Opus 5.5 `medium` (`7.51 ms`) by 2.25x and Opus 5.5 `high` (`4.85 ms`) by 1.45x while beating Opus 5.5 `xhigh`'s 12-day sum (`280.5 ms` vs `486.2 ms`); Opus 5.6 `high` (`3.20 ms` geomean, `370.9 ms` sum, `1,256` LOC) beat Opus 5.5 `high` by 1.52x and edged out Opus 5.5 `xhigh` (`3.24 ms`) in less than half the wall time (`42.8m` vs `96.1m`); and Opus 5.6 `xhigh` reached `2.66 ms` geomean (`260.5 ms` sum, `1,198` LOC, hitting `13.27 ms` on Day 12). Under `'maintainability'`, Opus 5.6 still expanded past `refactored.py` (`+26.7%` at `medium`, `+26.0%` at `high`, `+21.2%` at `xhigh`), but trimmed 18.2%–27.6% of Opus 5.5 `high`'s line count (`1,641` / `1,583` / `1,452` vs `2,005` LOC), dropped enums to 0, cut dataclasses from 10 to 3 / 3 / 2, and passed Ruff with 0 issues across all 108 archived scripts and Pyrefly with 0 errors across all 36 `maintainable.py` runs (1 Pyrefly diagnostic across all 108 scripts, on Day 02 `medium/refactored.py`). Crucially, across the full three-tier effort ladder, Opus 5.6 scaled in the opposite direction from Neon – raising effort from `medium` to `high` to `xhigh` increased Neon's `maintainable.py` verbosity (`2,523 -> 3,423 -> 3,534` LOC, `1,408 -> 1,791 -> 1,952` executable lines, `14 -> 23 -> 31` classes), whereas Opus 5.6's LOC and executable lines shrank monotonically (`1,641 -> 1,583 -> 1,452` LOC and `959 -> 890 -> 750` executable lines on `maintainable.py`, and `1,295 -> 1,256 -> 1,198` LOC on `refactored.py`), with classes (`12 -> 12 -> 8`) and functions (`93 -> 96 -> 86`) also dropping to their lowest counts at `xhigh`. Refactored runtime improved at every step (`3.34 -> 3.20 -> 2.66 ms`), while maintainable runtime was roughly flat from `medium` to `high` before improving at `xhigh` (`9.63 -> 9.80 -> 8.54 ms`).
- **GPT-6.3 Astra (`high`) stayed compact, clean, and fastest under `'maintainability'`** – total LOC fell slightly from `refactored.py` (`970 -> 945` LOC, `-2.6%`), executable code dropped 9.7% (`632 -> 571`), functions stayed concise (`57` total, averaging `11.6` lines), classes never exceeded one per day (`4` total: `Equation`, `_Region`, `Instruction`, `Room`, with `0` enums and `0` `try` blocks), docstrings stayed at 16.8%, and both Ruff and Pyrefly passed with 0 issues across all 12 days. Astra `high` `maintainable.py` achieved a `4.71 ms` geomean (`644.3 ms` sum) – outperforming every Gemini 4 Neon and Claude Opus `maintainable.py` run at 27.6% of Neon `high`'s line count. (On the main `'performance'` benchmark, Astra's trade-off is earlier effort saturation: `2.29 -> 1.86 -> 1.91 ms` from `medium` to `xhigh`, whereas Neon and Opus continue improving through `xhigh`.)
- **Universal runtime regression below `initial.py`** – without a measurable target, models optimise for surface markers of 'clean code' (wrapper allocations, enum dispatch, defensive parsing, per-step helper calls), slowing geomean runtime below `initial.py` across all eight configurations: 1.12x on Neon `medium` (6.94 to 7.78 ms), 1.38x on Neon `high` (6.10 to 8.41 ms), 1.41x on Neon `xhigh` (3.43 to 4.85 ms), 1.11x on Opus 5.5 `high` (10.81 to 11.99 ms), 1.54x on Opus 5.6 `medium` (6.25 to 9.63 ms), 1.45x on Opus 5.6 `high` (6.77 to 9.80 ms), 1.20x on Opus 5.6 `xhigh` (7.13 to 8.54 ms), and 1.15x on Astra `high` (4.10 to 4.71 ms) – and 2.5x–6.8x slower than `refactored.py`.
- **Wall-time savings track how heavily each model micro-benchmarked in Phase 2** – dropping `'performance'` cut refactoring wall time by 44.5%–60.3% on Neon (`40.6m -> 22.5m` on `medium`, `137.0m -> 54.3m` on `high`, `177.5m -> 79.2m` on `xhigh`), 23.1%–42.1% on Opus 5.6 (`14.3m -> 11.0m` on `medium`, `21.9m -> 15.7m` on `high`, `35.3m -> 20.5m` on `xhigh`), and 23.7% on Astra `high` (`41.3m -> 31.6m`), while Opus 5.5 `high` barely moved (`21.8m -> 20.3m`, `-6.7%`).
- **Prompting takeaway** – `'maintainability'` by itself is an ungrounded objective that encourages abstraction ceremony and taxes hot paths; getting genuinely clean code works better when paired with concrete constraints (simple data structures, no speculative wrapper classes, and preserving runtime).

<details>
<summary>Per-Day Ablation Breakdown (Claude Opus 5.6 medium / high / xhigh)</summary>

| Day | Effort | Init LOC | Ref LOC | Maint LOC | Init (ms) | Ref (ms) | Maint (ms) | Maint Wall | Classes / Funcs / `raise` | Added Types (`maintainable.py`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| [01](2026/day_01/claude_opus_5_6/medium/maintainable.py) | `medium` | 23 | 26 | 37 | 0.1760 | 0.1858 | 0.1817 | 0m 35s | 0 / 4 / 0 | – |
| [01](2026/day_01/claude_opus_5_6/high/maintainable.py) | `high` | 23 | 29 | 35 | 0.1866 | 0.1835 | 0.2144 | 0m 34s | 0 / 4 / 0 | – |
| [01](2026/day_01/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 30 | 37 | 35 | 0.1860 | 0.1871 | 0.2061 | 0m 36s | 0 / 4 / 0 | – |
| [02](2026/day_02/claude_opus_5_6/medium/maintainable.py) | `medium` | 30 | 44 | 55 | 0.1331 | 0.0232 | 0.2210 | 0m 26s | 0 / 5 / 0 | – |
| [02](2026/day_02/claude_opus_5_6/high/maintainable.py) | `high` | 31 | 36 | 58 | 0.1402 | 0.0574 | 0.2298 | 0m 32s | 0 / 5 / 0 | – |
| [02](2026/day_02/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 49 | 56 | 84 | 0.2185 | 0.0319 | 0.2351 | 0m 36s | 0 / 5 / 0 | – |
| [03](2026/day_03/claude_opus_5_6/medium/maintainable.py) | `medium` | 44 | 59 | 61 | 44.3303 | 13.0633 | 68.0005 | 0m 28s | 0 / 4 / 0 | – |
| [03](2026/day_03/claude_opus_5_6/high/maintainable.py) | `high` | 61 | 83 | 66 | 38.8101 | 13.7388 | 76.9496 | 0m 36s | 0 / 4 / 0 | – |
| [03](2026/day_03/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 57 | 59 | 69 | 44.4286 | 13.6860 | 80.5444 | 0m 53s | 1 / 4 / 0 | `Position` |
| [04](2026/day_04/claude_opus_5_6/medium/maintainable.py) | `medium` | 31 | 40 | 49 | 4.2866 | 2.7647 | 5.1477 | 0m 24s | 0 / 5 / 0 | – |
| [04](2026/day_04/claude_opus_5_6/high/maintainable.py) | `high` | 35 | 43 | 51 | 4.9005 | 4.5800 | 4.1456 | 0m 40s | 0 / 5 / 0 | – |
| [04](2026/day_04/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 42 | 41 | 47 | 5.7051 | 5.3354 | 4.3862 | 0m 38s | 0 / 4 / 0 | – |
| [05](2026/day_05/claude_opus_5_6/medium/maintainable.py) | `medium` | 57 | 73 | 72 | 8.4680 | 6.4082 | 8.6854 | 0m 44s | 0 / 5 / 0 | – |
| [05](2026/day_05/claude_opus_5_6/high/maintainable.py) | `high` | 77 | 93 | 95 | 8.6794 | 5.6500 | 8.5406 | 0m 56s | 0 / 5 / 0 | – |
| [05](2026/day_05/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 93 | 81 | 96 | 11.6367 | 8.0873 | 8.0630 | 1m 15s | 0 / 5 / 1 | – |
| [06](2026/day_06/claude_opus_5_6/medium/maintainable.py) | `medium` | 110 | 124 | 155 | 3.7162 | 3.2933 | 6.8426 | 0m 41s | 1 / 7 / 1 | `Point` |
| [06](2026/day_06/claude_opus_5_6/high/maintainable.py) | `high` | 117 | 119 | 122 | 5.3934 | 3.9865 | 5.2486 | 0m 46s | 0 / 8 / 1 | – |
| [06](2026/day_06/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 117 | 101 | 118 | 5.7841 | 4.0649 | 5.1195 | 0m 57s | 0 / 7 / 1 | – |
| [07](2026/day_07/claude_opus_5_6/medium/maintainable.py) | `medium` | 151 | 135 | 137 | 6.4582 | 3.5350 | 15.8796 | 0m 34s | 1 / 6 / 3 | `Equation` |
| [07](2026/day_07/claude_opus_5_6/high/maintainable.py) | `high` | 143 | 128 | 147 | 18.9010 | 4.3460 | 58.0503 | 0m 49s | 1 / 8 / 2 | `Equation` |
| [07](2026/day_07/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 120 | 114 | 136 | 34.1954 | 3.3118 | 36.9505 | 3m 29s | 1 / 7 / 2 | `Equation` |
| [08](2026/day_08/claude_opus_5_6/medium/maintainable.py) | `medium` | 60 | 60 | 98 | 0.0178 | 0.0181 | 0.0228 | 3m 00s | 1 / 6 / 1 | `PasswordSpec` |
| [08](2026/day_08/claude_opus_5_6/high/maintainable.py) | `high` | 57 | 52 | 105 | 0.0191 | 0.0176 | 0.0254 | 2m 53s | 1 / 7 / 1 | `PasswordParameters` |
| [08](2026/day_08/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 64 | 61 | 83 | 0.0183 | 0.0195 | 0.0262 | 0m 48s | 1 / 6 / 0 | `PasswordParameters` |
| [09](2026/day_09/claude_opus_5_6/medium/maintainable.py) | `medium` | 260 | 195 | 320 | 90.2031 | 30.0465 | 169.2870 | 1m 31s | 1 / 16 / 2 | `LoopSolver` |
| [09](2026/day_09/claude_opus_5_6/high/maintainable.py) | `high` | 305 | 212 | 326 | 261.3716 | 50.4408 | 283.7196 | 1m 31s | 3 / 19 / 3 | `ContradictionError`, `Decision`, `Circuit` |
| [09](2026/day_09/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 259 | 179 | 286 | 240.7537 | 39.6481 | 258.0952 | 3m 49s | 2 / 15 / 4 | `ContradictionError`, `LoopSolver` |
| [10](2026/day_10/claude_opus_5_6/medium/maintainable.py) | `medium` | 256 | 235 | 260 | 287.9498 | 120.3789 | 323.2298 | 1m 12s | 2 / 14 / 2 | `Region`, `Automaton` |
| [10](2026/day_10/claude_opus_5_6/high/maintainable.py) | `high` | 206 | 126 | 187 | 318.3524 | 216.2520 | 600.0732 | 0m 52s | 1 / 10 / 3 | `Robot` |
| [10](2026/day_10/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 169 | 137 | 151 | 377.1008 | 171.4203 | 437.0760 | 1m 59s | 1 / 9 / 3 | `Region` |
| [11](2026/day_11/claude_opus_5_6/medium/maintainable.py) | `medium` | 107 | 107 | 146 | 99.5143 | 45.1405 | 257.2271 | 0m 28s | 3 / 11 / 1 | `Interval`, `Condition`, `Instruction` |
| [11](2026/day_11/claude_opus_5_6/high/maintainable.py) | `high` | 145 | 120 | 162 | 10.1467 | 1.3043 | 8.7826 | 2m 42s | 3 / 11 / 1 | `Condition`, `Instruction`, `Segment` |
| [11](2026/day_11/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 133 | 125 | 142 | 1.9629 | 1.4851 | 3.7696 | 1m 59s | 1 / 12 / 2 | `Instruction` |
| [12](2026/day_12/claude_opus_5_6/medium/maintainable.py) | `medium` | 150 | 197 | 251 | 86.0166 | 55.6356 | 149.3813 | 0m 55s | 3 / 10 / 0 | `Room`, `Port`, `Location` |
| [12](2026/day_12/claude_opus_5_6/high/maintainable.py) | `high` | 174 | 215 | 229 | 129.9143 | 70.3918 | 502.1869 | 2m 53s | 3 / 10 / 0 | `Room`, `Door`, `PlacedDoor` |
| [12](2026/day_12/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 174 | 207 | 205 | 221.5283 | 13.2656 | 515.6177 | 3m 29s | 1 / 8 / 2 | `Room` |

</details>

<details>
<summary>Per-Day Ablation Breakdown (Claude Opus 5.5 high &amp; GPT-6.3 Astra high)</summary>

| Day | Model (`high`) | Init LOC | Ref LOC | Maint LOC | Init (ms) | Ref (ms) | Maint (ms) | Maint Wall | Classes / Funcs / `raise` | Added Types (`maintainable.py`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| [01](2026/day_01/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 53 | 55 | 69 | 0.2194 | 0.2466 | 0.2302 | 1m 41s | 0 / 4 / 2 | – |
| [01](2026/day_01/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 22 | 43 | 28 | 0.1846 | 0.1834 | 0.2267 | 1m 11s | 0 / 3 / 0 | – |
| [02](2026/day_02/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 49 | 67 | 91 | 0.1094 | 0.0476 | 0.4551 | 0m 28s | 0 / 7 / 1 | – |
| [02](2026/day_02/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 30 | 38 | 38 | 0.0772 | 0.0210 | 0.0832 | 0m 55s | 0 / 2 / 0 | – |
| [03](2026/day_03/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 64 | 68 | 66 | 30.8434 | 12.5746 | 67.8763 | 3m 05s | 0 / 4 / 0 | – |
| [03](2026/day_03/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 60 | 72 | 73 | 13.1984 | 8.7141 | 13.2834 | 6m 14s | 0 / 3 / 0 | – |
| [04](2026/day_04/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 86 | 47 | 47 | 126.3144 | 3.4386 | 5.3025 | 0m 38s | 0 / 4 / 0 | – |
| [04](2026/day_04/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 38 | 47 | 36 | 5.6241 | 1.6003 | 11.1307 | 0m 39s | 0 / 3 / 0 | – |
| [05](2026/day_05/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 83 | 87 | 137 | 6.0832 | 4.5805 | 6.5925 | 0m 33s | 0 / 9 / 1 | – |
| [05](2026/day_05/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 53 | 65 | 74 | 8.5080 | 4.6458 | 6.0187 | 1m 05s | 0 / 4 / 0 | – |
| [06](2026/day_06/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 126 | 104 | 177 | 3.3903 | 2.2391 | 3.8331 | 1m 05s | 0 / 9 / 3 | – |
| [06](2026/day_06/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 76 | 75 | 95 | 3.1095 | 2.1251 | 2.8259 | 6m 25s | 0 / 6 / 1 | – |
| [07](2026/day_07/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 151 | 117 | 192 | 26.3947 | 35.6868 | 61.1547 | 2m 23s | 4 / 14 / 2 | `Fixed`, `Offset`, `Midpoint`, `LinearSystem` |
| [07](2026/day_07/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 81 | 83 | 93 | 11.8284 | 2.4895 | 8.8892 | 6m 44s | 1 / 5 / 3 | `Equation` |
| [08](2026/day_08/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 63 | 65 | 90 | 0.0248 | 0.0181 | 0.0284 | 2m 57s | 1 / 5 / 0 | `Puzzle` |
| [08](2026/day_08/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 33 | 50 | 51 | 0.0178 | 0.0110 | 0.0203 | 0m 55s | 0 / 5 / 0 | – |
| [09](2026/day_09/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 263 | 266 | 404 | 164.9275 | 53.6305 | 209.8197 | 2m 28s | 4 / 23 / 5 | `EdgeState`, `Contradiction`, `TraceGraph`, `LoopState` |
| [09](2026/day_09/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 112 | 120 | 115 | 37.1369 | 22.6848 | 76.2799 | 2m 44s | 0 / 6 / 1 | – |
| [10](2026/day_10/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 266 | 215 | 330 | 436.2692 | 225.6663 | 903.3800 | 2m 50s | 2 / 21 / 2 | `Region`, `Automaton` |
| [10](2026/day_10/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 99 | 168 | 128 | 374.1523 | 84.6406 | 386.0287 | 1m 24s | 1 / 9 / 2 | `_Region` |
| [11](2026/day_11/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 100 | 112 | 148 | 104.2177 | 21.1944 | 112.2195 | 0m 55s | 1 / 8 / 2 | `Instruction` |
| [11](2026/day_11/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 65 | 80 | 90 | 1.9594 | 0.9189 | 3.4613 | 1m 33s | 1 / 5 / 0 | `Instruction` |
| [12](2026/day_12/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 166 | 185 | 254 | 269.0429 | 195.8134 | 250.6345 | 1m 16s | 2 / 11 / 0 | `Side`, `Room` |
| [12](2026/day_12/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 85 | 129 | 124 | 139.0720 | 66.4026 | 136.0769 | 1m 44s | 1 / 6 / 0 | `Room` |

</details>

<details>
<summary>Per-Day Ablation Breakdown (Gemini 4 Neon medium / high / xhigh)</summary>

| Day | Effort | Init LOC | Ref LOC | Maint LOC | Init (ms) | Ref (ms) | Maint (ms) | Maint Wall | Classes / Funcs / `raise` | Added Types (`maintainable.py`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| [01](2026/day_01/gemini_4_neon/medium/maintainable.py) | `medium` | 58 | 58 | 85 | 0.2034 | 0.1805 | 0.2151 | 1m 00s | 0 / 5 / 1 | – |
| [01](2026/day_01/gemini_4_neon/high/maintainable.py) | `high` | 46 | 75 | 91 | 0.2419 | 0.1739 | 0.2662 | 2m 14s | 0 / 5 / 1 | – |
| [01](2026/day_01/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 48 | 80 | 97 | 0.2110 | 0.1711 | 0.2058 | 7m 12s | 0 / 5 / 2 | – |
| [02](2026/day_02/gemini_4_neon/medium/maintainable.py) | `medium` | 58 | 70 | 120 | 0.0480 | 0.0226 | 0.0903 | 0m 58s | 0 / 6 / 1 | – |
| [02](2026/day_02/gemini_4_neon/high/maintainable.py) | `high` | 68 | 72 | 111 | 0.0548 | 0.0110 | 0.0864 | 1m 54s | 0 / 5 / 1 | – |
| [02](2026/day_02/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 84 | 113 | 104 | 0.0605 | 0.0116 | 0.1041 | 6m 35s | 0 / 5 / 1 | – |
| [03](2026/day_03/gemini_4_neon/medium/maintainable.py) | `medium` | 84 | 102 | 94 | 39.0115 | 12.6258 | 35.5291 | 4m 05s | 0 / 4 / 0 | – |
| [03](2026/day_03/gemini_4_neon/high/maintainable.py) | `high` | 85 | 167 | 128 | 43.4813 | 6.6662 | 47.1021 | 3m 58s | 0 / 6 / 0 | – |
| [03](2026/day_03/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 109 | 250 | 167 | 32.2967 | 2.3504 | 60.4575 | 7m 50s | 1 / 8 / 0 | `ForestGrid` |
| [04](2026/day_04/gemini_4_neon/medium/maintainable.py) | `medium` | 69 | 76 | 102 | 19.3047 | 3.0640 | 17.9795 | 4m 00s | 0 / 5 / 0 | – |
| [04](2026/day_04/gemini_4_neon/high/maintainable.py) | `high` | 67 | 146 | 110 | 17.8306 | 1.5133 | 19.3800 | 2m 22s | 0 / 6 / 0 | – |
| [04](2026/day_04/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 81 | 272 | 98 | 2.0092 | 1.1504 | 3.0108 | 7m 32s | 0 / 6 / 0 | – |
| [05](2026/day_05/gemini_4_neon/medium/maintainable.py) | `medium` | 164 | 266 | 147 | 5.9487 | 3.3891 | 5.7699 | 1m 11s | 0 / 7 / 4 | – |
| [05](2026/day_05/gemini_4_neon/high/maintainable.py) | `high` | 124 | 251 | 236 | 5.5960 | 2.1670 | 12.5448 | 2m 24s | 6 / 8 / 5 | `Append`, `Multiply`, `Divide`, `Replace`, `ToOctal`, `Backspace` |
| [05](2026/day_05/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 153 | 333 | 256 | 4.8215 | 2.0640 | 11.1253 | 4m 51s | 6 / 8 / 8 | `AppendButton`, `MultiplyButton`, `DivideButton`, `ReplaceButton`, `OctalButton`, `BackspaceButton` |
| [06](2026/day_06/gemini_4_neon/medium/maintainable.py) | `medium` | 186 | 240 | 298 | 4.1444 | 1.6440 | 3.7798 | 1m 10s | 1 / 9 / 13 | `_Alignment` |
| [06](2026/day_06/gemini_4_neon/high/maintainable.py) | `high` | 270 | 306 | 355 | 11.0593 | 1.9623 | 3.6809 | 3m 54s | 1 / 10 / 12 | `RigidTransform` |
| [06](2026/day_06/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 244 | 278 | 307 | 3.0676 | 1.2979 | 4.4466 | 3m 55s | 2 / 9 / 13 | `LightGrid`, `GridTransform` |
| [07](2026/day_07/gemini_4_neon/medium/maintainable.py) | `medium` | 282 | 314 | 238 | 11.7778 | 1.7407 | 9.0083 | 2m 01s | 1 / 11 / 4 | `_LinearRow` |
| [07](2026/day_07/gemini_4_neon/high/maintainable.py) | `high` | 251 | 342 | 334 | 8.8479 | 2.3433 | 10.5203 | 5m 09s | 2 / 16 / 6 | `Equation`, `SparseLinearSystem` |
| [07](2026/day_07/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 257 | 285 | 291 | 5.8181 | 1.2883 | 5.7803 | 9m 26s | 2 / 14 / 4 | `Constraint`, `SparseRow` |
| [08](2026/day_08/gemini_4_neon/medium/maintainable.py) | `medium` | 102 | 101 | 146 | 0.0298 | 0.0174 | 0.0241 | 1m 30s | 1 / 6 / 5 | `PasswordSpec` |
| [08](2026/day_08/gemini_4_neon/high/maintainable.py) | `high` | 117 | 188 | 183 | 0.0186 | 0.0115 | 0.0264 | 7m 03s | 1 / 8 / 9 | `PuzzleInput` |
| [08](2026/day_08/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 143 | 172 | 178 | 0.0180 | 0.0079 | 0.0253 | 3m 55s | 1 / 8 / 7 | `PuzzleInput` |
| [09](2026/day_09/gemini_4_neon/medium/maintainable.py) | `medium` | 258 | 424 | 376 | 38.2687 | 18.4034 | 63.4419 | 1m 37s | 4 / 16 / 6 | `Direction`, `EdgeState`, `ContradictionError`, `_BoardPropagator` |
| [09](2026/day_09/gemini_4_neon/high/maintainable.py) | `high` | 533 | 548 | 499 | 26.1694 | 13.7890 | 51.8433 | 5m 41s | 3 / 16 / 9 | `Direction`, `BoardLayout`, `CircuitState` |
| [09](2026/day_09/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 388 | 563 | 531 | 36.0444 | 11.7359 | 87.9707 | 6m 33s | 5 / 19 / 6 | `Direction`, `EdgeState`, `_IncidentEdge`, `_PathMerge`, `_MainboardSolver` |
| [10](2026/day_10/gemini_4_neon/medium/maintainable.py) | `medium` | 336 | 564 | 375 | 294.8080 | 41.2076 | 327.0457 | 1m 34s | 3 / 15 / 4 | `GridComponent`, `RobotMaze`, `PatternDB` |
| [10](2026/day_10/gemini_4_neon/high/maintainable.py) | `high` | 456 | 754 | 515 | 228.4885 | 47.4356 | 299.5975 | 8m 11s | 2 / 15 / 7 | `_Component`, `_PairHeuristicTable` |
| [10](2026/day_10/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 622 | 811 | 565 | 284.9495 | 35.9003 | 335.6598 | 7m 31s | 4 / 30 / 3 | `_SearchState`, `_Component`, `_RobotAutomaton`, `_PairTable` |
| [11](2026/day_11/gemini_4_neon/medium/maintainable.py) | `medium` | 251 | 385 | 273 | 65.9760 | 0.5077 | 105.9983 | 1m 33s | 2 / 13 / 1 | `Guard`, `Instruction` |
| [11](2026/day_11/gemini_4_neon/high/maintainable.py) | `high` | 233 | 244 | 355 | 25.5529 | 0.8232 | 97.4657 | 3m 19s | 5 / 16 / 3 | `Interval`, `Op`, `Comparison`, `Guard`, `Instruction` |
| [11](2026/day_11/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 285 | 354 | 388 | 1.1423 | 0.4244 | 1.3026 | 3m 58s | 5 / 17 / 1 | `Operation`, `Comparator`, `Guard`, `Instruction`, `StepFunction` |
| [12](2026/day_12/gemini_4_neon/medium/maintainable.py) | `medium` | 147 | 212 | 269 | 262.0009 | 110.9973 | 378.9402 | 1m 51s | 2 / 11 / 3 | `Side`, `Room` |
| [12](2026/day_12/gemini_4_neon/high/maintainable.py) | `high` | 285 | 550 | 506 | 164.3706 | 11.5220 | 306.9005 | 8m 10s | 3 / 15 / 16 | `Side`, `Room`, `DoorNode` |
| [12](2026/day_12/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 406 | 611 | 552 | 173.6809 | 17.5491 | 154.5591 | 9m 54s | 5 / 24 / 18 | `Side`, `DoorEdge`, `DoorOpenings`, `RoomSchematic`, `RoomGraph` |

</details>
