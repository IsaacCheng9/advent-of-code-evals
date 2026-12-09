# Advent of Code Evals

Two-phase LLM evaluation archive on Advent of Code puzzles, comparing **Gemini 4 Neon** (`antigravity`, `thought_level: medium | high`) and **Claude Opus 5.5** (`claudeAgent`, `effort: high | xhigh`).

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
| Claude Opus 5.5 | `high` | 18/18 | 1.78 ms | 112.5 ms | 26.1m (12.3m + 13.8m) | 876 |
| Claude Opus 5.5 | `xhigh` | 18/18 | 1.06 ms | 61.27 ms | 55.4m (23.1m + 32.3m) | 1,011 |
| Gemini 4 Neon | `medium` | 18/18 | 0.92 ms | 41.09 ms | 65.8m (38.4m + 27.4m) | 1,651 |
| Gemini 4 Neon | `high` | 18/18 | 0.68 ms | 28.64 ms | 198.6m (104.4m + 94.2m) | 2,095 |

### Per-Day Refactored Runtime

Bold marks the fastest verified run on each day and any run whose summed per-part 95% CI bounds overlap it.

| Day | Opus `high` | Opus `xhigh` | Gemini `medium` | Gemini `high` |
| --- | ---: | ---: | ---: | ---: |
| 01 | 0.25 ms | 0.19 ms | **0.18 ms** | **0.17 ms** |
| 02 | 0.048 ms | 0.018 ms | 0.023 ms | **0.011 ms** |
| 03 | 12.57 ms | 12.76 ms | 12.63 ms | **6.67 ms** |
| 04 | 3.44 ms | 2.85 ms | 3.06 ms | **1.51 ms** |
| 05 | 4.58 ms | 4.78 ms | 3.39 ms | **2.17 ms** |
| 06 | 2.24 ms | 1.97 ms | **1.64 ms** | 1.96 ms |
| 07 | 35.69 ms | 2.34 ms | **1.74 ms** | 2.34 ms |
| 08 | 0.018 ms | 0.017 ms | 0.017 ms | **0.011 ms** |
| 09 | 53.63 ms | 36.34 ms | 18.40 ms | **13.79 ms** |

<details>
<summary>Detailed Per-Day Metrics</summary>

Ref Bounds sums each part's exact 95% median CI endpoints (conservative bound on P1 + P2).

| Day | Model | Effort | Init (ms) | Ref (ms) | Ref Bounds (ms) | Speedup | LOC (Init -> Ref) | Wall (Init / Ref) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 01 | Claude Opus 5.5 | `high` | 0.22 | 0.25 | [0.243, 0.252] | 0.89x | 53 -> 55 | 30s / 29s |
| 01 | Claude Opus 5.5 | `xhigh` | 0.23 | 0.19 | [0.186, 0.191] | 1.21x | 57 -> 56 | 1m 12s / 1m 08s |
| 01 | Gemini 4 Neon | `medium` | 0.20 | 0.18 | [0.176, 0.185] | 1.13x | 58 -> 58 | 2m 47s / 1m 35s |
| 01 | Gemini 4 Neon | `high` | 0.24 | 0.17 | [0.169, 0.185] | 1.39x | 46 -> 75 | 3m 58s / 2m 09s |
| 02 | Claude Opus 5.5 | `high` | 0.11 | 0.048 | [0.0473, 0.0482] | 2.30x | 49 -> 67 | 44s / 38s |
| 02 | Claude Opus 5.5 | `xhigh` | 0.11 | 0.018 | [0.0181, 0.0191] | 6.25x | 70 -> 65 | 1m 42s / 1m 42s |
| 02 | Gemini 4 Neon | `medium` | 0.048 | 0.023 | [0.0224, 0.0228] | 2.12x | 58 -> 70 | 2m 28s / 2m 08s |
| 02 | Gemini 4 Neon | `high` | 0.055 | 0.011 | [0.0109, 0.0112] | 4.98x | 68 -> 72 | 7m 00s / 5m 23s |
| 03 | Claude Opus 5.5 | `high` | 30.84 | 12.57 | [12.55, 12.78] | 2.45x | 64 -> 68 | 1m 05s / 54s |
| 03 | Claude Opus 5.5 | `xhigh` | 67.51 | 12.76 | [12.73, 12.94] | 5.29x | 65 -> 79 | 2m 39s / 1m 59s |
| 03 | Gemini 4 Neon | `medium` | 39.01 | 12.63 | [12.47, 12.92] | 3.09x | 84 -> 102 | 3m 26s / 2m 59s |
| 03 | Gemini 4 Neon | `high` | 43.48 | 6.67 | [6.66, 6.68] | 6.52x | 85 -> 167 | 5m 43s / 8m 11s |
| 04 | Claude Opus 5.5 | `high` | 126.3 | 3.44 | [3.38, 3.48] | 36.7x | 86 -> 47 | 1m 14s / 1m 13s |
| 04 | Claude Opus 5.5 | `xhigh` | 4.87 | 2.85 | [2.62, 3.06] | 1.71x | 46 -> 69 | 2m 34s / 3m 16s |
| 04 | Gemini 4 Neon | `medium` | 19.30 | 3.06 | [3.04, 3.11] | 6.30x | 69 -> 76 | 3m 35s / 2m 17s |
| 04 | Gemini 4 Neon | `high` | 17.83 | 1.51 | [1.49, 1.54] | 11.8x | 67 -> 146 | 2m 48s / 8m 04s |
| 05 | Claude Opus 5.5 | `high` | 6.08 | 4.58 | [4.55, 4.62] | 1.33x | 83 -> 87 | 48s / 31s |
| 05 | Claude Opus 5.5 | `xhigh` | 8.48 | 4.78 | [4.71, 4.82] | 1.77x | 95 -> 107 | 1m 48s / 2m 42s |
| 05 | Gemini 4 Neon | `medium` | 5.95 | 3.39 | [3.32, 3.43] | 1.76x | 164 -> 266 | 2m 57s / 3m 47s |
| 05 | Gemini 4 Neon | `high` | 5.60 | 2.17 | [2.16, 2.19] | 2.58x | 124 -> 251 | 3m 07s / 7m 14s |
| 06 | Claude Opus 5.5 | `high` | 3.39 | 2.24 | [2.19, 2.33] | 1.51x | 126 -> 104 | 1m 14s / 1m 02s |
| 06 | Claude Opus 5.5 | `xhigh` | 3.46 | 1.97 | [1.92, 2.06] | 1.76x | 135 -> 128 | 1m 45s / 2m 04s |
| 06 | Gemini 4 Neon | `medium` | 4.14 | 1.64 | [1.63, 1.73] | 2.52x | 186 -> 240 | 2m 53s / 2m 23s |
| 06 | Gemini 4 Neon | `high` | 11.06 | 1.96 | [1.90, 2.11] | 5.64x | 270 -> 306 | 11m 31s / 6m 18s |
| 07 | Claude Opus 5.5 | `high` | 26.39 | 35.69 | [35.39, 36.55] | 0.74x | 151 -> 117 | 1m 50s / 1m 17s |
| 07 | Claude Opus 5.5 | `xhigh` | 7.39 | 2.34 | [2.32, 2.39] | 3.16x | 206 -> 205 | 4m 21s / 10m 12s |
| 07 | Gemini 4 Neon | `medium` | 11.78 | 1.74 | [1.67, 2.00] | 6.77x | 282 -> 314 | 4m 26s / 4m 15s |
| 07 | Gemini 4 Neon | `high` | 8.85 | 2.34 | [2.30, 2.47] | 3.78x | 251 -> 342 | 54m 43s / 31m 46s |
| 08 | Claude Opus 5.5 | `high` | 0.025 | 0.018 | [0.0177, 0.0189] | 1.37x | 63 -> 65 | 2m 58s / 5m 44s |
| 08 | Claude Opus 5.5 | `xhigh` | 0.031 | 0.017 | [0.0170, 0.0179] | 1.77x | 74 -> 71 | 3m 58s / 3m 40s |
| 08 | Gemini 4 Neon | `medium` | 0.030 | 0.017 | [0.0165, 0.0186] | 1.71x | 102 -> 101 | 6m 53s / 3m 23s |
| 08 | Gemini 4 Neon | `high` | 0.019 | 0.011 | [0.0109, 0.0127] | 1.62x | 117 -> 188 | 7m 25s / 9m 01s |
| 09 | Claude Opus 5.5 | `high` | 164.9 | 53.63 | [53.35, 53.99] | 3.08x | 263 -> 266 | 1m 55s / 2m 00s |
| 09 | Claude Opus 5.5 | `xhigh` | 70.21 | 36.34 | [35.74, 36.69] | 1.93x | 323 -> 231 | 3m 09s / 5m 34s |
| 09 | Gemini 4 Neon | `medium` | 38.27 | 18.40 | [18.34, 18.48] | 2.08x | 258 -> 424 | 8m 58s / 4m 37s |
| 09 | Gemini 4 Neon | `high` | 26.17 | 13.79 | [13.74, 13.89] | 1.90x | 533 -> 548 | 8m 08s / 16m 04s |

</details>
