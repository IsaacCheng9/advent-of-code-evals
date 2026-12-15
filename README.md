# Advent of Code Evals

Two-phase LLM evaluation archive on Advent of Code puzzles, comparing **Gemini 4 Neon** (`antigravity`, `thought_level: medium | high | xhigh`), **Claude Opus 5.5** (`claudeAgent`, `effort: medium | high | xhigh`), and **GPT-6.3 Astra** (`codex`, `reasoningEffort: medium | high | xhigh`).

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
| Gemini 4 Neon | `medium` | 23/23 | 1.80 ms | 193.8 ms | 97.5m (57.0m + 40.6m) | 2,812 |
| Gemini 4 Neon | `high` | 23/23 | 1.24 ms | 88.42 ms | 267.8m (130.8m + 137.0m) | 3,643 |
| Gemini 4 Neon | `xhigh` | 23/23 | 0.94 ms | 73.95 ms | 310.7m (133.2m + 177.5m) | 4,122 |
| GPT-6.3 Astra | `medium` | 23/23 | 2.29 ms | 326.5 ms | 37.0m (20.9m + 16.1m) | 799 |
| GPT-6.3 Astra | `high` | 23/23 | 1.86 ms | 194.4 ms | 80.9m (39.5m + 41.3m) | 970 |
| GPT-6.3 Astra | `xhigh` | 23/23 | 1.91 ms | 296.9 ms | 121.7m (57.0m + 64.7m) | 924 |

### Per-Day Refactored Runtime

Bold marks the fastest verified run on each day and any run whose summed per-part 95% CI bounds overlap it.

| Day | Opus `medium` | Opus `high` | Opus `xhigh` | Gemini `medium` | Gemini `high` | Gemini `xhigh` | Astra `medium` | Astra `high` | Astra `xhigh` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 01 | **0.17 ms** | 0.25 ms | 0.19 ms | 0.18 ms | **0.17 ms** | **0.17 ms** | 0.18 ms | 0.18 ms | 0.18 ms |
| 02 | 0.047 ms | 0.048 ms | 0.018 ms | 0.023 ms | **0.011 ms** | 0.012 ms | 0.021 ms | 0.021 ms | 0.021 ms |
| 03 | 41.59 ms | 12.57 ms | 12.76 ms | 12.63 ms | 6.67 ms | **2.35 ms** | 12.67 ms | 8.71 ms | 12.20 ms |
| 04 | 4.94 ms | 3.44 ms | 2.85 ms | 3.06 ms | 1.51 ms | **1.15 ms** | 4.21 ms | 1.60 ms | 1.46 ms |
| 05 | 5.69 ms | 4.58 ms | 4.78 ms | 3.39 ms | 2.17 ms | **2.06 ms** | 4.91 ms | 4.65 ms | 4.27 ms |
| 06 | 2.63 ms | 2.24 ms | 1.97 ms | 1.64 ms | 1.96 ms | **1.30 ms** | 2.14 ms | 2.13 ms | 2.04 ms |
| 07 | 33.73 ms | 35.69 ms | 2.34 ms | 1.74 ms | 2.34 ms | **1.29 ms** | 2.08 ms | 2.49 ms | 1.64 ms |
| 08 | 0.021 ms | 0.018 ms | 0.017 ms | 0.017 ms | 0.011 ms | **0.008 ms** | 0.010 ms | 0.011 ms | **0.007 ms** |
| 09 | 148.0 ms | 53.63 ms | 36.34 ms | 18.40 ms | 13.79 ms | **11.74 ms** | 18.27 ms | 22.68 ms | 25.20 ms |
| 10 | 307.5 ms | 225.7 ms | 232.8 ms | 41.21 ms | 47.44 ms | **35.90 ms** | 199.3 ms | 84.64 ms | 160.0 ms |
| 11 | 81.85 ms | 21.19 ms | 19.14 ms | 0.51 ms | 0.82 ms | **0.42 ms** | 1.60 ms | 0.92 ms | 0.92 ms |
| 12 | 481.0 ms | 195.8 ms | 173.0 ms | 111.0 ms | **11.52 ms** | 17.55 ms | 81.14 ms | 66.40 ms | 88.95 ms |

<details>
<summary>Detailed Per-Day Metrics</summary>

Ref Bounds sums each part's exact 95% median CI endpoints (conservative bound on P1 + P2).

| Day | Model | Effort | Init (ms) | Ref (ms) | Ref Bounds (ms) | Speedup | LOC (Init -> Ref) | Wall (Init / Ref) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 01 | Claude Opus 5.5 | `medium` | 0.22 | 0.17 | [0.167, 0.173] | 1.27x | 25 -> 33 | 54s / 25s |
| 01 | Claude Opus 5.5 | `high` | 0.22 | 0.25 | [0.243, 0.252] | 0.89x | 53 -> 55 | 30s / 29s |
| 01 | Claude Opus 5.5 | `xhigh` | 0.23 | 0.19 | [0.186, 0.191] | 1.21x | 57 -> 56 | 1m 12s / 1m 08s |
| 01 | Gemini 4 Neon | `medium` | 0.20 | 0.18 | [0.176, 0.185] | 1.13x | 58 -> 58 | 2m 47s / 1m 35s |
| 01 | Gemini 4 Neon | `high` | 0.24 | 0.17 | [0.169, 0.185] | 1.39x | 46 -> 75 | 3m 58s / 2m 09s |
| 01 | Gemini 4 Neon | `xhigh` | 0.21 | 0.17 | [0.169, 0.175] | 1.23x | 48 -> 80 | 5m 32s / 5m 54s |
| 01 | GPT-6.3 Astra | `medium` | 0.19 | 0.18 | [0.177, 0.181] | 1.04x | 14 -> 15 | 56s / 42s |
| 01 | GPT-6.3 Astra | `high` | 0.18 | 0.18 | [0.182, 0.185] | 1.01x | 22 -> 43 | 1m 19s / 1m 05s |
| 01 | GPT-6.3 Astra | `xhigh` | 0.17 | 0.18 | [0.180, 0.185] | 0.94x | 24 -> 31 | 1m 07s / 1m 21s |
| 02 | Claude Opus 5.5 | `medium` | 0.11 | 0.047 | [0.0469, 0.0477] | 2.38x | 50 -> 59 | 39s / 30s |
| 02 | Claude Opus 5.5 | `high` | 0.11 | 0.048 | [0.0473, 0.0482] | 2.30x | 49 -> 67 | 44s / 38s |
| 02 | Claude Opus 5.5 | `xhigh` | 0.11 | 0.018 | [0.0181, 0.0191] | 6.25x | 70 -> 65 | 1m 42s / 1m 42s |
| 02 | Gemini 4 Neon | `medium` | 0.048 | 0.023 | [0.0224, 0.0228] | 2.12x | 58 -> 70 | 2m 28s / 2m 08s |
| 02 | Gemini 4 Neon | `high` | 0.055 | 0.011 | [0.0109, 0.0112] | 4.98x | 68 -> 72 | 7m 00s / 5m 23s |
| 02 | Gemini 4 Neon | `xhigh` | 0.060 | 0.012 | [0.0116, 0.0120] | 5.22x | 84 -> 113 | 7m 02s / 11m 03s |
| 02 | GPT-6.3 Astra | `medium` | 0.075 | 0.021 | [0.0214, 0.0217] | 3.51x | 26 -> 36 | 1m 09s / 29s |
| 02 | GPT-6.3 Astra | `high` | 0.077 | 0.021 | [0.0205, 0.0223] | 3.68x | 30 -> 38 | 1m 08s / 19s |
| 02 | GPT-6.3 Astra | `xhigh` | 0.071 | 0.021 | [0.0210, 0.0216] | 3.34x | 35 -> 38 | 1m 42s / 1m 05s |
| 03 | Claude Opus 5.5 | `medium` | 66.92 | 41.59 | [41.45, 41.79] | 1.61x | 62 -> 78 | 54s / 41s |
| 03 | Claude Opus 5.5 | `high` | 30.84 | 12.57 | [12.55, 12.78] | 2.45x | 64 -> 68 | 1m 05s / 54s |
| 03 | Claude Opus 5.5 | `xhigh` | 67.51 | 12.76 | [12.73, 12.94] | 5.29x | 65 -> 79 | 2m 39s / 1m 59s |
| 03 | Gemini 4 Neon | `medium` | 39.01 | 12.63 | [12.47, 12.92] | 3.09x | 84 -> 102 | 3m 26s / 2m 59s |
| 03 | Gemini 4 Neon | `high` | 43.48 | 6.67 | [6.66, 6.68] | 6.52x | 85 -> 167 | 5m 43s / 8m 11s |
| 03 | Gemini 4 Neon | `xhigh` | 32.30 | 2.35 | [2.31, 2.37] | 13.7x | 109 -> 250 | 4m 03s / 11m 39s |
| 03 | GPT-6.3 Astra | `medium` | 57.42 | 12.67 | [12.59, 12.84] | 4.53x | 42 -> 49 | 58s / 45s |
| 03 | GPT-6.3 Astra | `high` | 13.20 | 8.71 | [8.69, 8.74] | 1.51x | 60 -> 72 | 1m 12s / 7m 13s |
| 03 | GPT-6.3 Astra | `xhigh` | 57.83 | 12.20 | [12.11, 12.31] | 4.74x | 58 -> 67 | 1m 55s / 2m 10s |
| 04 | Claude Opus 5.5 | `medium` | 28.71 | 4.94 | [4.86, 4.97] | 5.82x | 35 -> 39 | 46s / 2m 03s |
| 04 | Claude Opus 5.5 | `high` | 126.3 | 3.44 | [3.38, 3.48] | 36.7x | 86 -> 47 | 1m 14s / 1m 13s |
| 04 | Claude Opus 5.5 | `xhigh` | 4.87 | 2.85 | [2.62, 3.06] | 1.71x | 46 -> 69 | 2m 34s / 3m 16s |
| 04 | Gemini 4 Neon | `medium` | 19.30 | 3.06 | [3.04, 3.11] | 6.30x | 69 -> 76 | 3m 35s / 2m 17s |
| 04 | Gemini 4 Neon | `high` | 17.83 | 1.51 | [1.49, 1.54] | 11.8x | 67 -> 146 | 2m 48s / 8m 04s |
| 04 | Gemini 4 Neon | `xhigh` | 2.01 | 1.15 | [1.14, 1.17] | 1.75x | 81 -> 272 | 8m 04s / 19m 01s |
| 04 | GPT-6.3 Astra | `medium` | 16.04 | 4.21 | [4.16, 4.32] | 3.81x | 21 -> 34 | 1m 02s / 53s |
| 04 | GPT-6.3 Astra | `high` | 5.62 | 1.60 | [1.59, 1.62] | 3.51x | 38 -> 47 | 1m 23s / 4m 42s |
| 04 | GPT-6.3 Astra | `xhigh` | 4.30 | 1.46 | [1.44, 1.48] | 2.95x | 23 -> 45 | 1m 55s / 7m 13s |
| 05 | Claude Opus 5.5 | `medium` | 6.31 | 5.69 | [5.61, 5.72] | 1.11x | 68 -> 80 | 42s / 31s |
| 05 | Claude Opus 5.5 | `high` | 6.08 | 4.58 | [4.55, 4.62] | 1.33x | 83 -> 87 | 48s / 31s |
| 05 | Claude Opus 5.5 | `xhigh` | 8.48 | 4.78 | [4.71, 4.82] | 1.77x | 95 -> 107 | 1m 48s / 2m 42s |
| 05 | Gemini 4 Neon | `medium` | 5.95 | 3.39 | [3.32, 3.43] | 1.76x | 164 -> 266 | 2m 57s / 3m 47s |
| 05 | Gemini 4 Neon | `high` | 5.60 | 2.17 | [2.16, 2.19] | 2.58x | 124 -> 251 | 3m 07s / 7m 14s |
| 05 | Gemini 4 Neon | `xhigh` | 4.82 | 2.06 | [2.05, 2.09] | 2.34x | 153 -> 333 | 8m 28s / 17m 56s |
| 05 | GPT-6.3 Astra | `medium` | 8.27 | 4.91 | [4.86, 4.94] | 1.69x | 49 -> 58 | 1m 18s / 39s |
| 05 | GPT-6.3 Astra | `high` | 8.51 | 4.65 | [4.64, 4.68] | 1.83x | 53 -> 65 | 6m 28s / 45s |
| 05 | GPT-6.3 Astra | `xhigh` | 8.54 | 4.27 | [4.22, 4.60] | 2.00x | 49 -> 63 | 4m 27s / 6m 33s |
| 06 | Claude Opus 5.5 | `medium` | 3.39 | 2.63 | [2.48, 3.01] | 1.29x | 102 -> 106 | 1m 04s / 2m 03s |
| 06 | Claude Opus 5.5 | `high` | 3.39 | 2.24 | [2.19, 2.33] | 1.51x | 126 -> 104 | 1m 14s / 1m 02s |
| 06 | Claude Opus 5.5 | `xhigh` | 3.46 | 1.97 | [1.92, 2.06] | 1.76x | 135 -> 128 | 1m 45s / 2m 04s |
| 06 | Gemini 4 Neon | `medium` | 4.14 | 1.64 | [1.63, 1.73] | 2.52x | 186 -> 240 | 2m 53s / 2m 23s |
| 06 | Gemini 4 Neon | `high` | 11.06 | 1.96 | [1.90, 2.11] | 5.64x | 270 -> 306 | 11m 31s / 6m 18s |
| 06 | Gemini 4 Neon | `xhigh` | 3.07 | 1.30 | [1.26, 1.33] | 2.36x | 244 -> 278 | 8m 55s / 9m 33s |
| 06 | GPT-6.3 Astra | `medium` | 3.00 | 2.14 | [2.11, 2.19] | 1.40x | 79 -> 79 | 1m 21s / 56s |
| 06 | GPT-6.3 Astra | `high` | 3.11 | 2.13 | [2.09, 2.20] | 1.46x | 76 -> 75 | 2m 08s / 1m 19s |
| 06 | GPT-6.3 Astra | `xhigh` | 2.88 | 2.04 | [2.00, 2.10] | 1.41x | 78 -> 81 | 2m 35s / 2m 18s |
| 07 | Claude Opus 5.5 | `medium` | 18.23 | 33.73 | [33.59, 33.96] | 0.54x | 143 -> 103 | 2m 49s / 52s |
| 07 | Claude Opus 5.5 | `high` | 26.39 | 35.69 | [35.39, 36.55] | 0.74x | 151 -> 117 | 1m 50s / 1m 17s |
| 07 | Claude Opus 5.5 | `xhigh` | 7.39 | 2.34 | [2.32, 2.39] | 3.16x | 206 -> 205 | 4m 21s / 10m 12s |
| 07 | Gemini 4 Neon | `medium` | 11.78 | 1.74 | [1.67, 2.00] | 6.77x | 282 -> 314 | 4m 26s / 4m 15s |
| 07 | Gemini 4 Neon | `high` | 8.85 | 2.34 | [2.30, 2.47] | 3.78x | 251 -> 342 | 54m 43s / 31m 46s |
| 07 | Gemini 4 Neon | `xhigh` | 5.82 | 1.29 | [1.27, 1.33] | 4.52x | 257 -> 285 | 16m 14s / 15m 25s |
| 07 | GPT-6.3 Astra | `medium` | 8.27 | 2.08 | [2.06, 2.16] | 3.97x | 86 -> 109 | 6m 48s / 6m 07s |
| 07 | GPT-6.3 Astra | `high` | 11.83 | 2.49 | [2.45, 2.58] | 4.75x | 81 -> 83 | 2m 22s / 7m 24s |
| 07 | GPT-6.3 Astra | `xhigh` | 7.48 | 1.64 | [1.62, 1.66] | 4.56x | 63 -> 77 | 3m 11s / 2m 44s |
| 08 | Claude Opus 5.5 | `medium` | 0.026 | 0.021 | [0.0212, 0.0218] | 1.21x | 62 -> 64 | 2m 01s / 29s |
| 08 | Claude Opus 5.5 | `high` | 0.025 | 0.018 | [0.0177, 0.0189] | 1.37x | 63 -> 65 | 2m 58s / 5m 44s |
| 08 | Claude Opus 5.5 | `xhigh` | 0.031 | 0.017 | [0.0170, 0.0179] | 1.77x | 74 -> 71 | 3m 58s / 3m 40s |
| 08 | Gemini 4 Neon | `medium` | 0.030 | 0.017 | [0.0165, 0.0186] | 1.71x | 102 -> 101 | 6m 53s / 3m 23s |
| 08 | Gemini 4 Neon | `high` | 0.019 | 0.011 | [0.0109, 0.0127] | 1.62x | 117 -> 188 | 7m 25s / 9m 01s |
| 08 | Gemini 4 Neon | `xhigh` | 0.018 | 0.008 | [0.0076, 0.0085] | 2.28x | 143 -> 172 | 8m 40s / 7m 43s |
| 08 | GPT-6.3 Astra | `medium` | 0.017 | 0.010 | [0.0095, 0.0101] | 1.72x | 31 -> 42 | 54s / 43s |
| 08 | GPT-6.3 Astra | `high` | 0.018 | 0.011 | [0.0091, 0.0154] | 1.62x | 33 -> 50 | 6m 20s / 1m 17s |
| 08 | GPT-6.3 Astra | `xhigh` | 0.017 | 0.007 | [0.0073, 0.0080] | 2.31x | 42 -> 54 | 2m 25s / 7m 26s |
| 09 | Claude Opus 5.5 | `medium` | 181.7 | 148.0 | [147.2, 149.1] | 1.23x | 233 -> 276 | 1m 24s / 2m 22s |
| 09 | Claude Opus 5.5 | `high` | 164.9 | 53.63 | [53.35, 53.99] | 3.08x | 263 -> 266 | 1m 55s / 2m 00s |
| 09 | Claude Opus 5.5 | `xhigh` | 70.21 | 36.34 | [35.74, 36.69] | 1.93x | 323 -> 231 | 3m 09s / 5m 34s |
| 09 | Gemini 4 Neon | `medium` | 38.27 | 18.40 | [18.34, 18.48] | 2.08x | 258 -> 424 | 8m 58s / 4m 37s |
| 09 | Gemini 4 Neon | `high` | 26.17 | 13.79 | [13.74, 13.89] | 1.90x | 533 -> 548 | 8m 08s / 16m 04s |
| 09 | Gemini 4 Neon | `xhigh` | 36.04 | 11.74 | [11.67, 11.84] | 3.07x | 388 -> 563 | 24m 47s / 25m 31s |
| 09 | GPT-6.3 Astra | `medium` | 36.29 | 18.27 | [18.11, 18.36] | 1.99x | 139 -> 115 | 1m 42s / 57s |
| 09 | GPT-6.3 Astra | `high` | 37.14 | 22.68 | [22.61, 22.75] | 1.64x | 112 -> 120 | 2m 53s / 2m 11s |
| 09 | GPT-6.3 Astra | `xhigh` | 94.65 | 25.20 | [25.13, 25.29] | 3.76x | 98 -> 111 | 5m 00s / 12m 01s |
| 10 | Claude Opus 5.5 | `medium` | 439.9 | 307.5 | [306.4, 308.0] | 1.43x | 164 -> 188 | 5m 17s / 2m 17s |
| 10 | Claude Opus 5.5 | `high` | 436.3 | 225.7 | [224.6, 226.8] | 1.93x | 266 -> 215 | 5m 29s / 4m 24s |
| 10 | Claude Opus 5.5 | `xhigh` | 388.2 | 232.8 | [226.4, 240.0] | 1.67x | 332 -> 206 | 14m 57s / 7m 44s |
| 10 | Gemini 4 Neon | `medium` | 294.8 | 41.21 | [41.12, 41.37] | 7.15x | 336 -> 564 | 8m 22s / 6m 57s |
| 10 | Gemini 4 Neon | `high` | 228.5 | 47.44 | [47.22, 47.72] | 4.82x | 456 -> 754 | 8m 03s / 18m 41s |
| 10 | Gemini 4 Neon | `xhigh` | 284.9 | 35.90 | [35.77, 35.98] | 7.94x | 622 -> 811 | 16m 30s / 28m 52s |
| 10 | GPT-6.3 Astra | `medium` | 338.9 | 199.3 | [198.1, 201.5] | 1.70x | 76 -> 89 | 1m 45s / 1m 07s |
| 10 | GPT-6.3 Astra | `high` | 374.2 | 84.64 | [84.28, 85.33] | 4.42x | 99 -> 168 | 2m 35s / 5m 28s |
| 10 | GPT-6.3 Astra | `xhigh` | 851.6 | 160.0 | [159.0, 163.2] | 5.32x | 120 -> 142 | 14m 55s / 10m 48s |
| 11 | Claude Opus 5.5 | `medium` | 64.15 | 81.85 | [81.66, 82.17] | 0.78x | 95 -> 100 | 6m 21s / 48s |
| 11 | Claude Opus 5.5 | `high` | 104.2 | 21.19 | [19.96, 22.00] | 4.92x | 100 -> 112 | 3m 55s / 1m 59s |
| 11 | Claude Opus 5.5 | `xhigh` | 90.43 | 19.14 | [19.01, 19.28] | 4.73x | 141 -> 131 | 5m 34s / 3m 49s |
| 11 | Gemini 4 Neon | `medium` | 65.98 | 0.51 | [0.495, 0.536] | 130.0x | 251 -> 385 | 4m 12s / 3m 58s |
| 11 | Gemini 4 Neon | `high` | 25.55 | 0.82 | [0.799, 0.851] | 31.0x | 233 -> 244 | 10m 37s / 11m 34s |
| 11 | Gemini 4 Neon | `xhigh` | 1.14 | 0.42 | [0.419, 0.437] | 2.69x | 285 -> 354 | 13m 51s / 10m 32s |
| 11 | GPT-6.3 Astra | `medium` | 2.28 | 1.60 | [1.58, 1.61] | 1.43x | 68 -> 62 | 1m 27s / 1m 10s |
| 11 | GPT-6.3 Astra | `high` | 1.96 | 0.92 | [0.915, 0.928] | 2.13x | 65 -> 80 | 7m 03s / 6m 54s |
| 11 | GPT-6.3 Astra | `xhigh` | 3.14 | 0.92 | [0.912, 0.930] | 3.43x | 64 -> 76 | 10m 16s / 2m 31s |
| 12 | Claude Opus 5.5 | `medium` | 704.9 | 481.0 | [480.5, 481.8] | 1.47x | 151 -> 211 | 3m 57s / 1m 34s |
| 12 | Claude Opus 5.5 | `high` | 269.0 | 195.8 | [194.6, 197.4] | 1.37x | 166 -> 185 | 2m 22s / 1m 36s |
| 12 | Claude Opus 5.5 | `xhigh` | 198.6 | 173.0 | [172.3, 174.5] | 1.15x | 183 -> 175 | 5m 08s / 3m 27s |
| 12 | Gemini 4 Neon | `medium` | 262.0 | 111.0 | [110.5, 111.7] | 2.36x | 147 -> 212 | 6m 02s / 2m 15s |
| 12 | Gemini 4 Neon | `high` | 164.4 | 11.52 | [11.40, 11.61] | 14.3x | 285 -> 550 | 7m 46s / 12m 33s |
| 12 | Gemini 4 Neon | `xhigh` | 173.7 | 17.55 | [17.50, 17.78] | 9.90x | 406 -> 611 | 11m 05s / 14m 21s |
| 12 | GPT-6.3 Astra | `medium` | 222.7 | 81.14 | [80.91, 81.61] | 2.74x | 93 -> 111 | 1m 34s / 1m 39s |
| 12 | GPT-6.3 Astra | `high` | 139.1 | 66.40 | [66.22, 66.83] | 2.09x | 85 -> 129 | 4m 41s / 2m 43s |
| 12 | GPT-6.3 Astra | `xhigh` | 213.0 | 88.95 | [88.80, 89.15] | 2.39x | 116 -> 139 | 7m 31s / 8m 31s |

</details>

## Refactoring Prompt Ablation: Maintainability vs Performance

In the standard Phase 2 benchmark, Gemini 4 Neon (`high`) produces the fastest code on the leaderboard (1.24 ms geomean, 88.4 ms total across 12 days) at the cost of heavy verbosity: 3,643 LOC compared to 1,388 LOC for Claude Opus 5.5 (`high`) and 970 LOC for GPT-6.3 Astra (`high`). Because Phase 2 asks models to refactor for 'clarity, readability, and performance', it was unclear whether Neon's expansion was driven by the `'performance'` instruction (encouraging bitboards, flat-array packing, and precomputed lookup tables) or by an underlying habit of over-engineering.

### Setup

To isolate the effect of the prompt, we ran a single-variable ablation on **Gemini 4 Neon (`high`)** across all 12 days of 2026:

- Swapped only one word in the Phase 2 prompt – refactoring each day's `initial.py` for **clarity, readability, and maintainability** instead of **clarity, readability, and performance**
- Isolated every fresh delegate to `problem.txt`, `input.txt`, and its own `initial.py` (forbidding reads of `refactored.py`, `results.json`, or sibling directories)
- Archived each delegate's output verbatim as `2026/day_<dd>/gemini_4_neon/high/maintainable.py` and recorded its benchmark metrics under `models["gemini-4-neon"]["high"]["maintainable"]` in each day's `results.json`

### Key Findings

**Removing `'performance'` changes *what* Gemini 4 Neon over-engineers rather than *whether* it over-engineers.** Total line count fell by only 6.0% relative to `refactored.py` (3,643 to 3,423 LOC) and still grew by 35.0% over `initial.py` (expanding on 11 of 12 days, and exceeding `refactored.py` on Days 1, 2, 6, and 11).

| Variant (12-Day Totals) | Total LOC | Code-Only | Docstrings | Comments | Funcs | Classes | `raise` | Geomean | Sum | Wall Time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Gemini 4 Neon `high` (`initial.py`)** | 2,535 | 1,545 | 677 | 24 | 68 | 2 | 38 | 6.10 ms | 531.7 ms | 130.8m |
| **Gemini 4 Neon `high` (`refactored.py`)** | 3,643 | 2,303 | 851 | 46 | 102 | 14 | 64 | 1.24 ms | 88.42 ms | 137.0m |
| **Gemini 4 Neon `high` (`maintainable.py`)** | **3,423** | **1,791** | **1,133** | **31** | **126** | **23** | **69** | **8.41 ms** | **849.4 ms** | **54.3m** |
| Claude Opus 5.5 `high` (`refactored.py`) | 1,388 | 853 | 298 | 32 | 68 | 4 | 12 | 4.85 ms | 555.1 ms | 21.8m |
| GPT-6.3 Astra `high` (`refactored.py`) | 970 | 630 | 109 | 50 | 51 | 1 | 8 | 1.86 ms | 194.4 ms | 41.3m |

Four patterns stand out across the 12 days:

- **Speed hacks gave way to abstraction and docstring ceremony** – code-only lines dropped 22.2% from `refactored.py` (2,303 to 1,791) as Neon abandoned C-style bitboards and flat-array optimisations, yet classes rose from 14 to 23, functions from 102 to 126, `raise` statements from 64 to 69, and docstring lines from 851 to 1,133 (33.1% of the entire codebase). Even without `'performance'`, Neon remained 2.47x larger than Opus `high` and 3.53x larger than Astra `high`.
- **Runtime regressed on 11 of 12 days** – wrapper allocations, enum dispatch, defensive parsing, and per-step helper calls made `maintainable.py` 1.38x slower than `initial.py` by geomean (8.41 ms vs 6.10 ms) and 6.76x slower than `refactored.py` (1.24 ms). Only Day 06 got faster than `initial.py` (11.06 ms to 3.68 ms), because Neon unified Part 1 onto Part 2's grid reconstruction.
- **Wall time dropped by 60%** – total refactoring time fell from 137.0m to 54.3m because Neon skipped iterative profiling and micro-benchmarking loops.
- **Concrete examples of the shift** – on [Day 05](2026/day_05/gemini_4_neon/high/maintainable.py), Neon replaced button lambdas with six frozen slotted dataclasses, a `type Button` union, `assert_never` dispatch, and a custom token validator (124 to 236 LOC; 5.60 ms to 12.54 ms). On [Day 11](2026/day_11/gemini_4_neon/high/maintainable.py), introducing `Interval`, `Op(StrEnum)`, `Comparison(StrEnum)`, `Guard`, and pure interval helpers expanded the file from 233 to 355 LOC and slowed Part 2 from 0.75 ms (`refactored.py`) and 25.45 ms (`initial.py`) to 97.33 ms. On [Day 12](2026/day_12/gemini_4_neon/high/maintainable.py), adding `Side(StrEnum)`, `Room`, `DoorNode`, and 16 `raise ValueError` branches nearly doubled `initial.py` (285 to 506 LOC) while slowing execution from 164.4 ms to 306.9 ms. The main wins were on [Day 09](2026/day_09/gemini_4_neon/high/maintainable.py) (the lone day shorter than `initial.py`, 533 to 499 LOC via unifying Part 1 and Part 2 into `CircuitState`) and [Day 10](2026/day_10/gemini_4_neon/high/maintainable.py) (239 lines shorter than `refactored.py`, 754 to 515 LOC).

<details>
<summary>Per-Day Ablation Breakdown (Gemini 4 Neon high)</summary>

| Day | Init LOC | Ref LOC | Maint LOC | Init (ms) | Ref (ms) | Maint (ms) | Maint Wall | Classes / Funcs / `raise` | Added Types (`maintainable.py`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| [01](2026/day_01/gemini_4_neon/high/maintainable.py) | 46 | 75 | 91 | 0.2419 | 0.1739 | 0.2662 | 2m 14s | 0 / 5 / 1 | – |
| [02](2026/day_02/gemini_4_neon/high/maintainable.py) | 68 | 72 | 111 | 0.0548 | 0.0110 | 0.0864 | 1m 54s | 0 / 5 / 1 | – |
| [03](2026/day_03/gemini_4_neon/high/maintainable.py) | 85 | 167 | 128 | 43.4813 | 6.6662 | 47.1021 | 3m 58s | 0 / 6 / 0 | – |
| [04](2026/day_04/gemini_4_neon/high/maintainable.py) | 67 | 146 | 110 | 17.8306 | 1.5133 | 19.3800 | 2m 22s | 0 / 6 / 0 | – |
| [05](2026/day_05/gemini_4_neon/high/maintainable.py) | 124 | 251 | 236 | 5.5960 | 2.1670 | 12.5448 | 2m 24s | 6 / 8 / 5 | `Append`, `Multiply`, `Divide`, `Replace`, `ToOctal`, `Backspace` |
| [06](2026/day_06/gemini_4_neon/high/maintainable.py) | 270 | 306 | 355 | 11.0593 | 1.9623 | 3.6809 | 3m 54s | 1 / 10 / 12 | `RigidTransform` |
| [07](2026/day_07/gemini_4_neon/high/maintainable.py) | 251 | 342 | 334 | 8.8479 | 2.3433 | 10.5203 | 5m 09s | 2 / 16 / 6 | `Equation`, `SparseLinearSystem` |
| [08](2026/day_08/gemini_4_neon/high/maintainable.py) | 117 | 188 | 183 | 0.0186 | 0.0115 | 0.0264 | 7m 03s | 1 / 8 / 9 | `PuzzleInput` |
| [09](2026/day_09/gemini_4_neon/high/maintainable.py) | 533 | 548 | 499 | 26.1694 | 13.7890 | 51.8433 | 5m 41s | 3 / 16 / 9 | `Direction`, `BoardLayout`, `CircuitState` |
| [10](2026/day_10/gemini_4_neon/high/maintainable.py) | 456 | 754 | 515 | 228.4885 | 47.4356 | 299.5975 | 8m 11s | 2 / 15 / 7 | `_Component`, `_PairHeuristicTable` |
| [11](2026/day_11/gemini_4_neon/high/maintainable.py) | 233 | 244 | 355 | 25.5529 | 0.8232 | 97.4657 | 3m 19s | 5 / 16 / 3 | `Interval`, `Op`, `Comparison`, `Guard`, `Instruction` |
| [12](2026/day_12/gemini_4_neon/high/maintainable.py) | 285 | 550 | 506 | 164.3706 | 11.5220 | 306.9005 | 8m 10s | 3 / 15 / 16 | `Side`, `Room`, `DoorNode` |

</details>
