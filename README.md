# Advent of Code Evals

An archive of LLM-written Advent of Code solutions, comparing how four frontier models solve and then refactor the same puzzles. Every script is checked against the accepted answers and benchmarked by the same harness.

All 12 model and effort combinations solved all 23 parts of Advent of Code 2026 on the first try, so correctness does not separate them. The differences are in how fast the code runs, how much of it there is, and how long the model took to write it.

## 2026 Summary

Ranked by the geometric mean of each day's refactored runtime, fastest first. A day's runtime is its Part 1 and Part 2 medians added together. Solve and refactor times are how long the model spent writing the code across all days.

| Model | Effort | First-Try Parts | Geomean Runtime | Total Runtime | Lines of Code | Solve Time | Refactor Time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | `xhigh` | 23/23 | 0.94 ms | 73.95 ms | 4,122 | 133.2m | 177.5m |
| Gemini 4 Neon | `high` | 23/23 | 1.24 ms | 88.42 ms | 3,643 | 130.8m | 137.0m |
| Gemini 4 Neon | `medium` | 23/23 | 1.80 ms | 193.8 ms | 2,812 | 57.0m | 40.6m |
| GPT-6.3 Astra | `high` | 23/23 | 1.86 ms | 194.4 ms | 970 | 39.5m | 41.3m |
| GPT-6.3 Astra | `xhigh` | 23/23 | 1.91 ms | 296.9 ms | 924 | 57.0m | 64.7m |
| GPT-6.3 Astra | `medium` | 23/23 | 2.29 ms | 326.5 ms | 799 | 20.9m | 16.1m |
| Claude Opus 5.6 | `xhigh` | 23/23 | 2.66 ms | 260.5 ms | 1,198 | 30.6m | 35.3m |
| Claude Opus 5.6 | `high` | 23/23 | 3.20 ms | 370.9 ms | 1,256 | 21.0m | 21.9m |
| Claude Opus 5.5 | `xhigh` | 23/23 | 3.24 ms | 486.2 ms | 1,523 | 48.8m | 47.3m |
| Claude Opus 5.6 | `medium` | 23/23 | 3.34 ms | 280.5 ms | 1,295 | 36.0m | 14.3m |
| Claude Opus 5.5 | `high` | 23/23 | 4.85 ms | 555.1 ms | 1,388 | 24.1m | 21.8m |
| Claude Opus 5.5 | `medium` | 23/23 | 7.51 ms | 1107.1 ms | 1,337 | 26.8m | 14.6m |

See [2026 per-day results](2026/README.md) for every day's runtimes, confidence intervals, line counts, and model time.

## Key Takeaways

- **Gemini 4 Neon writes the fastest code, and the most of it** – it takes the top three places, but needs 2.1x to 4.5x as many lines as other models at the same effort, and over five hours of model time at `xhigh`
- **GPT-6.3 Astra writes the shortest code** – it stays under 1,000 lines at every effort level and runs second only to Neon, though going from `high` to `xhigh` adds model time without making the code faster
- **Claude Opus 5.6 beats Opus 5.5 overall, but a few days drive much of the gap** – its geomean is 1.2x to 2.2x faster and its code is shorter in total, but it was faster on nine of the 12 days at `medium`, seven at `high`, and only four at `xhigh`, where its lead comes from Days 11 and 12
- **More effort reliably speeds up Neon, but not Opus 5.6** – going from `medium` to `xhigh` made Neon's code faster on all 12 days and grew it from 2,812 to 4,122 lines, while Opus 5.6's got faster on only three days and shrank from 1,295 to 1,198 lines

Each combination has one recorded run per day, so treat small gaps as noise.

## Does the Refactoring Prompt Matter?

The refactoring prompt asks for 'clarity, readability, and performance'. To see how much the last word matters, eight of the combinations repeated the refactor with 'performance' swapped for 'maintainability'.

| Model | Effort | Geomean Before Refactor | Geomean (Performance) | Geomean (Maintainability) | Lines (Performance) | Lines (Maintainability) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GPT-6.3 Astra | `high` | 4.10 ms | 1.86 ms | 4.71 ms | 970 | 945 |
| Gemini 4 Neon | `xhigh` | 3.43 ms | 0.94 ms | 4.85 ms | 4,122 | 3,534 |
| Gemini 4 Neon | `medium` | 6.94 ms | 1.80 ms | 7.78 ms | 2,812 | 2,523 |
| Gemini 4 Neon | `high` | 6.10 ms | 1.24 ms | 8.41 ms | 3,643 | 3,423 |
| Claude Opus 5.6 | `xhigh` | 7.13 ms | 2.66 ms | 8.54 ms | 1,198 | 1,452 |
| Claude Opus 5.6 | `medium` | 6.25 ms | 3.34 ms | 9.63 ms | 1,295 | 1,641 |
| Claude Opus 5.6 | `high` | 6.77 ms | 3.20 ms | 9.80 ms | 1,256 | 1,583 |
| Claude Opus 5.5 | `high` | 10.81 ms | 4.85 ms | 11.99 ms | 1,388 | 2,005 |

- **Every combination ended up with a slower geomean than the code it started from** – by 1.1x to 1.5x, where the performance prompt had made every geomean faster
- **'Maintainability' produced more structure, not always less code** – every combination added functions and classes, and both Claude models wrote 21% to 44% more lines than under the performance prompt
- **Refactoring took less model time** – by 7% to 60%, with the largest savings on Neon

The [full ablation write-up](2026/ABLATION.md) covers the setup, findings per model, and per-day results.

## How It Works

Each day runs in two phases, with a fresh agent for the second:

1. **Solve** – the model solves Part 1 without seeing Part 2, then extends its script once Part 1 is verified. The result is `initial.py`.
2. **Refactor** – a new agent reads the puzzle, the input, and that `initial.py`, then rewrites it for clarity, readability, and performance. The result is `refactored.py`, which the leaderboard measures.

A shared coordinator makes all Advent of Code requests, then verifies and times every script itself.

| Model | Provider | Effort Setting |
| --- | --- | --- |
| Gemini 4 Neon | `antigravity` | `thought_level` |
| Claude Opus 5.5 and 5.6 | `claudeAgent` | `effort` |
| GPT-6.3 Astra | `codex` | `reasoningEffort` |

### Timing

- Each script runs in its own subprocess, and each part gets one untimed warmup call followed by 20 timed calls
- Every call uses a freshly executed module, so caches and other module-level state start cold
- The reported runtime is the median, stored in `results.json` with its mean, minimum, and an exact 95% confidence interval where there are enough runs to compute one
- Slow solutions get fewer runs: at most three when the first takes over 500 ms, and none after a call that exceeds 2 s (if that call is the warmup, it becomes the only sample)

## Repository Layout

```text
2026/
├── README.md               # Per-day results, generated from results.json
├── ABLATION.md             # Refactoring prompt ablation
└── day_01/
    ├── problem.txt
    ├── input.txt
    ├── results.json        # Metrics for every model and effort
    └── claude_opus_5_6/
        └── high/
            ├── initial.py
            ├── refactored.py
            └── maintainable.py   # Ablation runs only
.agents/skills/aoc-bench/   # Orchestration skill and helper script
tests/                      # Tests for the helper script
```

Every solution exposes `part_one(text: str)` and `part_two(text: str)`. The [aoc-bench skill](.agents/skills/aoc-bench/SKILL.md) documents the full workflow for running a new day.

## Running It Locally

You need [uv](https://docs.astral.sh/uv/), which installs the pinned Python 3.15. Solutions use only the standard library.

```bash
uv sync

# Benchmark one script.
uv run python .agents/skills/aoc-bench/scripts/aoc.py eval \
  --script 2026/day_01/claude_opus_5_5/high/initial.py \
  --input 2026/day_01/input.txt

# Re-time all initial and refactored solutions for a year (--day <D> for one day).
uv run python .agents/skills/aoc-bench/scripts/aoc.py retime --year 2026

# Regenerate the leaderboard above and 2026/README.md from results.json.
uv run python .agents/skills/aoc-bench/scripts/aoc.py summary --year 2026 --write
```
