# Advent of Code Evals

Two-phase LLM evaluation archive on Advent of Code puzzles, comparing **Gemini 4 Neon** (`antigravity`, `thought_level: high`) and **Claude Opus 5.5** (`claudeAgent`, `effort: high`).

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

To re-benchmark every recorded script for a year under the current harness (preserving provider, wall time, attempts, notes, and verified answers), run `uv run python .agents/skills/aoc-bench/scripts/aoc.py retime --year 2026`; add `--day <D>` to retime a single day.

## 2026 Summary

| Day | Model | Effort | Initial (ms / LOC / Wall) | Refactored (ms / LOC / Wall) | Attempts (P1/P2) |
| --- | --- | --- | --- | --- | --- |
| 01 | Claude Opus 5.5 | `high` | 0.2677 ms / 53 / 30s | 0.1935 ms / 55 / 29s | 1 / 1 |
| 01 | Gemini 4 Neon | `high` | 0.2309 ms / 46 / 238s | 0.1764 ms / 75 / 129s | 1 / 1 |
| 02 | Claude Opus 5.5 | `high` | 0.1106 ms / 49 / 44s | 0.0497 ms / 67 / 38s | 1 / 1 |
| 02 | Gemini 4 Neon | `high` | 0.0531 ms / 68 / 420s | 0.0128 ms / 72 / 323s | 1 / 1 |
| 03 | Claude Opus 5.5 | `high` | 30.0973 ms / 64 / 65s | 12.4398 ms / 68 / 54s | 1 / 1 |
| 03 | Gemini 4 Neon | `high` | 42.6051 ms / 85 / 343s | 6.7741 ms / 167 / 491s | 1 / 1 |
| 04 | Claude Opus 5.5 | `high` | 126.1282 ms / 86 / 74s | 3.9502 ms / 47 / 73s | 1 / 1 |
| 04 | Gemini 4 Neon | `high` | 18.2068 ms / 67 / 168s | 1.5550 ms / 146 / 484s | 1 / 1 |
| 05 | Claude Opus 5.5 | `high` | 6.1896 ms / 83 / 48s | 4.7969 ms / 87 / 31s | 1 / 1 |
| 05 | Gemini 4 Neon | `high` | 5.6297 ms / 124 / 187s | 2.2046 ms / 251 / 434s | 1 / 1 |
| 06 | Claude Opus 5.5 | `high` | 3.6530 ms / 126 / 74s | 2.3813 ms / 104 / 62s | 1 / 1 |
| 06 | Gemini 4 Neon | `high` | 11.8038 ms / 270 / 691s | 2.0515 ms / 306 / 378s | 1 / 1 |
| 07 | Claude Opus 5.5 | `high` | 28.3532 ms / 151 / 110s | 0.0021 ms (17.6 ms cold) / 117 / 77s | 1 / 1 |
| 07 | Gemini 4 Neon | `high` | 8.8132 ms / 251 / 3283s | 2.3456 ms / 342 / 1906s | 1 / 1 |
