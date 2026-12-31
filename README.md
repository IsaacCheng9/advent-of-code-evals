# Advent of Code Evals

This project compares the code that four AI models write for the same programming puzzles. Each model solved all 12 days of [Advent of Code](https://adventofcode.com/2026/about) 2026, then refactored its own solutions. Every script is checked against the accepted answers and timed in the same way.

Each day's puzzle has two parts, and the second is only revealed once the first is solved. The last day has just one, which makes 23 parts in total.

> **Disclosure:** I work at Google, which develops Gemini, one of the models compared here. This is a personal project and isn't affiliated with my work at Google.

## Main Findings

Every model solved all 23 parts on the first try, at every effort level. What separates them is how fast their code runs, how long it is, and how long it took to write.

- **Gemini 4 Neon writes the fastest code, but also the longest** – it takes the top three places on the leaderboard with 2,812 to 4,122 lines, while each GPT-6.3 Astra entry has 970 lines or fewer
- **One run isn't enough to rank close models** – at `high` effort, Claude Opus 5.6 was well behind Astra in the first run, ahead in the second, and nearly level in the third
- **The model doing the refactoring matters more than the code it starts from** – comparing relative speeds on the same puzzle at `high` effort, it explained about half of the variation, against about a fifth for the starting code
- **Small changes to the prompt matter** – asking for 'maintainability' instead of 'performance' left code slower than before the refactor, until the prompt also ruled out slowdowns
- **Passing the real puzzle doesn't mean a script works in general** – 87 of the 564 scripts failed at least one extra test

## How It Works

Each day has two phases:

1. **Solve** – the model solves Part 1 without seeing Part 2, then extends its script once Part 1 is accepted. The result is `initial.py`.
2. **Refactor** – a fresh agent running the same model rewrites that script for 'clarity, readability, and performance'. The result is `refactored.py`, which the leaderboard measures.

Each model ran at three effort levels (`medium`, `high`, and `xhigh`), which control how much it thinks before answering. These are each provider's own settings, so `high` on one model isn't the same amount of thinking as `high` on another.

Runtimes are compared using the geometric mean, or 'geomean', of the 12 daily runtimes. It gives every day equal weight, so making a quick day twice as fast counts as much as doing the same on a slow one.

The leaderboard uses one run per day, so treat small gaps as noise.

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

## Follow-Up Experiments

The first three experiments cover all 12 days with Neon, Astra, and Opus 5.6 at `high` effort. The tables show geomean runtimes, so lower is better.

### How Much Does One Run Vary?

Each model refactored its own `initial.py` two more times.

| Model | Run 1 (Leaderboard) | Run 2 | Run 3 |
| --- | ---: | ---: | ---: |
| Gemini 4 Neon | 1.24 ms | 1.37 ms | 1.43 ms |
| GPT-6.3 Astra | 1.86 ms | 2.12 ms | 2.04 ms |
| Claude Opus 5.6 | 3.20 ms | 1.76 ms | 2.06 ms |

- Neon was fastest in all three runs
- Opus 5.6 varied most, and its leaderboard run was its slowest on 11 of the 12 days
- Each model's code length stayed within 11% across its three runs

Read the [full repeat-run write-up](2026/REPEATS.md).

### Does the Starting Code Matter?

Each model normally refactors its own `initial.py`. Here, each one also refactored the other two models' scripts, without being told who wrote them.

| Refactored By | From Neon's Code | From Astra's Code | From Opus 5.6's Code |
| --- | ---: | ---: | ---: |
| Gemini 4 Neon | 1.24 ms | 1.31 ms | 1.53 ms |
| GPT-6.3 Astra | 1.93 ms | 1.86 ms | 2.03 ms |
| Claude Opus 5.6 | 1.84 ms | 1.62 ms | 3.20 ms |

- Neon produced the fastest code from all three starting points
- Starting code affected length: every model wrote its longest code from Neon's scripts and its shortest from Astra's

Read the [full starting-code write-up](2026/SWAP.md).

### Does the Refactoring Prompt Matter?

The standard prompt asks for 'clarity, readability, and performance'. One variation replaced 'performance' with 'maintainability', and another also told the model not to make either part slower than `initial.py`.

| Model | Before Refactoring | Performance | Maintainability | Maintainability, No Slower |
| --- | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | 6.10 ms | 1.24 ms | 8.41 ms | 3.53 ms |
| GPT-6.3 Astra | 4.10 ms | 1.86 ms | 4.71 ms | 3.00 ms |
| Claude Opus 5.6 | 6.77 ms | 3.20 ms | 9.80 ms | 4.55 ms |

- Asking only for maintainability made the code slower than before the refactor, for every model and effort level tested
- Ruling out slowdowns worked: 35 of 36 scripts were at least as fast overall as the code they started from
- That version was also shorter than the maintainability-only one, with fewer classes

Read the [full prompt write-up](2026/ABLATION.md), which also covers Opus 5.5 and other effort levels.

### Do the Solutions Work on Other Inputs?

A script can pass the real puzzle by relying on something that happens to be true of that one input. For example, some Day 12 scripts assume every door is in the middle of a wall. To find these, all 564 scripts from the leaderboard and the experiments ran against extra tests for their own day, including unusual inputs that the puzzle rules allow. There are 20 to 82 tests per day, and 519 in total.

| Model | `high` Scripts That Passed Every Test |
| --- | ---: |
| Gemini 4 Neon | 88/96 |
| GPT-6.3 Astra | 86/96 |
| Claude Opus 5.6 | 77/96 |

- Across all models and effort levels, 477 of the 564 scripts passed every test
- Refactoring fixed failures in 32 scripts and introduced them in 23, of which 14 were by Opus 5.6
- Fast code can still be general: the fastest `high` scripts on Days 10 and 12 passed every test

Opus 5.5 isn't in the table because it only took part in some of the experiments. Read the [full generality write-up](2026/GENERALITY.md).

## Timing

- Each script runs in its own process
- Each part gets one untimed warmup call, then 20 timed calls, and the reported runtime is the median
- Every call reloads the script, so results it saved during the previous call are gone
- Slow solutions get fewer runs: at most three if the first takes over 500 ms, and no more after a call that takes over 2 s. If that call is the warmup, it becomes the only result.
- `results.json` also stores the mean, the minimum, and a 95% confidence interval where there are enough runs

## Repository Layout

```text
2026/
├── README.md               # Per-day results, generated from results.json
├── REPEATS.md              # Repeat-run experiment
├── SWAP.md                 # Starting-code swap experiment
├── ABLATION.md             # Refactoring prompt experiment
├── GENERALITY.md           # Generality audit of all 564 scripts
└── day_01/
    ├── problem.txt         # Not in git, see below
    ├── input.txt           # Not in git, see below
    ├── results.json        # Metrics for every model and effort
    └── claude_opus_5_6/
        └── high/
            ├── initial.py
            ├── refactored.py
            ├── refactored_2.py          # Repeat runs (high only)
            ├── refactored_3.py          # Repeat runs (high only)
            ├── refactored_from_*.py     # Started from another model's code (high only)
            ├── maintainable.py          # Prompt asks for maintainability
            └── maintainable_guarded.py  # Same, but no slower than initial.py (high only)
.agents/skills/aoc-bench/   # Orchestration skill and helper script
scripts/generality/         # Generality audit runner and per-day oracles
tests/                      # Tests for the benchmark helper and generality audit
```

Every solution exposes `part_one(text: str)` and `part_two(text: str)`. The [aoc-bench skill](.agents/skills/aoc-bench/SKILL.md) documents the full workflow for running a new day.

## Running It Locally

You need [uv](https://docs.astral.sh/uv/), which installs the pinned Python 3.15. Solutions use only the standard library.

Puzzle text and inputs aren't included, because [Advent of Code asks people not to republish them](https://adventofcode.com/2026/about). The `eval`, `retime`, and `validate` commands below need an `input.txt` for each day they run on. To download your own, save your Advent of Code session cookie to `.config/cookie` and run `fetch`. The recorded answers and timings are for my inputs, so they won't match yours. The 12 tests that check those answers are skipped if the inputs are missing, and can fail with your own. If you've already solved a day, `fetch` also replaces its recorded answers in `results.json`.

```bash
uv sync

# Download your own puzzle text and input for one day.
uv run python .agents/skills/aoc-bench/scripts/aoc.py fetch --year 2026 --day 1

# Benchmark one script.
uv run python .agents/skills/aoc-bench/scripts/aoc.py eval \
  --script 2026/day_01/claude_opus_5_5/high/initial.py \
  --input 2026/day_01/input.txt

# Re-time all initial and refactored solutions for a year (--day <D> for one day).
uv run python .agents/skills/aoc-bench/scripts/aoc.py retime --year 2026

# Regenerate the leaderboard above and 2026/README.md from results.json.
uv run python .agents/skills/aoc-bench/scripts/aoc.py summary --year 2026 --write

# Validate all generality audit oracles against input.txt and verified_answers.
uv run python -m scripts.generality validate

# Run the generality audit across archived solutions (--day <D> for one day).
uv run python -m scripts.generality run --timeout 5.0
```
