# Advent of Code Evals

An archive of LLM-written Advent of Code solutions, comparing how four frontier models solve and then refactor the same puzzles. Every script is checked against the accepted answers and benchmarked by the same harness.

> **Disclosure:** I work at Google, which develops Gemini, one of the models compared here. This is a personal project and isn't affiliated with my work at Google.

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
- **GPT-6.3 Astra writes the shortest code** – it stays under 1,000 lines at every effort level and holds second place on the single-run leaderboard, though going from `high` to `xhigh` adds model time without making the code faster, and Claude Opus 5.6 matched it in repeat refactors at `high`
- **Claude Opus 5.6 beats Opus 5.5 overall, with high run-to-run variance** – on the main leaderboard its geomean is 1.2x to 2.2x faster at the same effort and its code is shorter in total, though it was faster on nine of the 12 days at `medium`, seven at `high`, and only four at `xhigh` (where Days 11 and 12 drive the lead). In the repeat refactors at `high`, the two Opus 5.6 repeats beat Opus 5.5 `high` on 10 and 11 of 12 days and beat Opus 5.6 `xhigh`'s single run on nine and 12 of 12 days.
- **Neon's code was faster at `xhigh` than at `medium` on all 12 days, Opus 5.6's on only three** – over the same step, Neon's code grew from 2,812 to 4,122 lines while Opus 5.6's shrank from 1,295 to 1,198

Nine combinations have one recorded run per day; the three `high` combinations for Neon, Astra, and Opus 5.6 have three recorded refactors per day (see below), and the leaderboard above uses the first (`refactored.py`). Treat small single-run gaps as noise.

## How Much Does One Run Vary?

To separate model differences from run-to-run variance, Gemini 4 Neon, GPT-6.3 Astra, and Claude Opus 5.6 each refactored the same `initial.py` two more times at `high` effort across all 12 days (`refactored_2.py` and `refactored_3.py`, 72 runs in total). Every repeat passed all verified answers and was timed sequentially after all agents finished.

| Model (`high`) | Geomean (Orig) | Geomean (Run 2) | Geomean (Run 3) | Lines (Orig / R2 / R3) | Median Spread (All 3) | Median Spread (R2 vs R3) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | 1.24 ms | 1.37 ms | 1.43 ms | 3,643 / 3,420 / 3,470 | 1.21x | 1.12x |
| GPT-6.3 Astra | 1.86 ms | 2.12 ms | 2.04 ms | 970 / 876 / 934 | 1.23x | 1.10x |
| Claude Opus 5.6 | 3.20 ms | 1.76 ms | 2.06 ms | 1,256 / 1,216 / 1,309 | 1.90x | 1.46x |

- **Neon stayed fastest in every run, and code length held steady** – Neon led on geomean in all three runs (1.34 ms across all 36 scripts, against 2.00 ms for Astra and 2.26 ms for Opus 5.6) and beat Astra on 10 to 11 of 12 days in every run. Total lines stayed within 11% across runs for every model, so Neon's 3.7x to 3.9x line-count gap over Astra is consistent rather than a one-off.
- **One run cannot reliably rank Opus 5.6 against Astra at `high`** – Astra led on the original run (1.86 ms vs 3.20 ms), Opus 5.6 led on run 2 (1.76 ms vs 2.12 ms), and run 3 was level (2.06 ms vs 2.04 ms), with their three-run ranges overlapping on nine of 12 days. Both Opus 5.6 repeats also beat Opus 5.6 `xhigh`'s single run (2.66 ms); effort-level gaps inside a model family can sit within single-run noise.
- **Opus 5.6 varied most, and some of its fastest repeats narrowed generality** – its original run was its slowest on 11 of 12 days (against three of 12 for Neon and Astra), and even comparing run 2 against run 3 on the same day it showed a 1.46x median daily spread versus 1.10x for Astra and 1.12x for Neon. Part of its gain came from stricter assumptions that the original did not make: Day 09 run 2 dropped its backtracking fallback (raising `ValueError` if deduction stalls), and Day 12 runs 2 and 3 assumed rooms connect only through middle doors (7.79x spread on Day 12).
- **Repeat wall times are not directly comparable** – 32 of the 72 repeat runs lost wall time to API capacity errors or dropped and stalled connections (recorded under `notes` in `results.json`), and the original runs were not audited for similar delays. Execution runtimes were unaffected because all 72 repeats were timed sequentially on an idle machine afterwards.

## Does the Starting Code Matter?

Because each model normally refactors its own `initial.py`, Gemini 4 Neon, GPT-6.3 Astra, and Claude Opus 5.6 each refactored the other two models' `initial.py` scripts at `high` effort across all 12 days (`72` blind runs, staged without model names and timed sequentially afterwards).

| Refactorer \ Starting Code | Neon `initial.py` (`6.10 ms`, 2,535 LOC) | Astra `initial.py` (`4.10 ms`, 754 LOC) | Opus 5.6 `initial.py` (`6.77 ms`, 1,374 LOC) | Row Geomean |
| --- | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | 1.24 ms (3,643) | 1.31 ms (2,600) | 1.53 ms (2,781) | 1.36 ms |
| GPT-6.3 Astra | 1.93 ms (1,496) | 1.86 ms (970) | 2.03 ms (1,157) | 1.94 ms |
| Claude Opus 5.6 | 1.84 ms (1,377) | 1.62 ms (1,007) | 3.20 ms (1,256) | 2.12 ms |
| Column Geomean | 1.64 ms | 1.58 ms | 2.15 ms | |

- **Who refactors dominates what they start from** – a within-day ANOVA on log runtime attributes `50.7%` of variance to the refactorer against `19.2%` to the starting code (`66.7%` vs `14.5%` when replacing the diagonal with three-run repeat medians to remove Opus 5.6's slow first run). Neon won every column on both geomean and daily wins (`7` to `9` of 12 days), and its slowest column (`1.53 ms`) still beat both rivals' best.
- **Starting code leaves a strong length and style fingerprint** – every refactorer wrote its longest code on Neon's `initial.py` and its shortest on Astra's, and starting Neon from Astra's baseline trimmed `1,043` lines (`3,643` down to `2,600`) at nearly the same speed (`1.31 ms` vs `1.24 ms`). On Day 09, starting code drove `67.8%` of runtime variance because both Neon and Astra carried over Opus 5.6's heavier all-tiles edge-decision propagation loop.
- **Opus 5.6 beat Astra on both swapped codebases, with caveats** – it averaged `1.62 ms` on Astra's code and `1.84 ms` on Neon's (never slower than its own three-run self-refactor maximum), though its fastest Day 12 swaps relied on narrower input assumptions, including one script that raises `ValueError` on the worked example

The [full swap write-up](2026/SWAP.md) covers the blind setup, variance decomposition, style transfer, hard-day breakdowns, caveats, and per-day results.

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

Adding a runtime-floor guardrail at `high` effort ('without making either part slower than `initial.py`', treating it as a floor to hold rather than a target to minimise and forbidding clarity-for-speed trade-offs; `36` blind runs as `maintainable_guarded.py`) reversed the slowdown without collapsing into micro-optimisation:

| Model (`high`) | Geomean (Initial) | Geomean (Performance) | Geomean (Maintainability) | Geomean (Guarded) | Lines (Maint / Guarded) | Classes (Maint / Guarded) | Parts `<= initial` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-6.3 Astra | 4.10 ms | 1.86 ms | 4.71 ms | 3.00 ms | 945 / 910 | 4 / 1 | 23/23 |
| Gemini 4 Neon | 6.10 ms | 1.24 ms | 8.41 ms | 3.53 ms | 3,423 / 3,129 | 23 / 11 | 19/23 |
| Claude Opus 5.6 | 6.77 ms | 3.20 ms | 9.80 ms | 4.55 ms | 1,583 / 1,339 | 12 / 8 | 23/23 |

- **The runtime floor held** – `35` of `36` guarded scripts (`65` of `69` scored parts, and `0/51` CI-significant regressions on the nine non-sub-millisecond days) held or beat `initial.py`, and all `36` beat unguarded `maintainable.py`
- **No collapse into `refactored.py`** – guarded geomeans landed squarely between `initial.py` (`0.58x`–`0.73x`) and `refactored.py` (`1.42x`–`2.84x`), while every model trimmed lines and speculative classes compared with unguarded `maintainable.py`

The [full ablation write-up](2026/ABLATION.md) covers the setup, constraint compliance, findings per model, and per-day results for both ablations.

## How General Are the Solutions?

Passing `input.txt` does not show whether a script overfitted to quirks of the official puzzle input. All `564` archived scripts across `12` days and `7` phases were audited against `519` deterministic test cases (`121` Tier 1 worked examples and `input.txt`-shaped baselines, plus `398` Tier 2 specification stress tests), totalling `24,393` evaluations – each script in its own subprocess with a fresh module reload per case – at a `5.0 s` per-case timeout.

| Model | Core `initial` (36) | Core `refactored` (36) | High All Phases | High Eval Pass Rate | Regressions vs `initial.py` |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | 32/36 (88.9%) | 32/36 (88.9%) | 88/96 (91.7%) | 4,096/4,152 (98.65%) | 2/132 (1.5%) |
| GPT-6.3 Astra | 28/36 (77.8%) | 29/36 (80.6%) | 86/96 (89.6%) | 4,113/4,152 (99.06%) | 1/108 (0.9%) |
| Claude Opus 5.6 | 30/36 (83.3%) | 31/36 (86.1%) | 77/96 (80.2%) | 4,049/4,152 (97.52%) | 14/132 (10.6%) |
| Claude Opus 5.5* | 26/36 (72.2%) | 28/36 (77.8%) | 28/36 (77.8%) | 1,526/1,557 (98.01%) | 6/48 (12.5%) |

*Opus 5.5 ran three high-effort phases (`36` scripts) rather than seven (`96`).

- **Overall pass rates stay high on evaluations (`98.24%`) but expose clear script-level cracks (`84.6%`)** – `477/564` scripts passed every test case, with five of the 12 days sweeping `47/47` (Days 01, 02, 04, 05, and 11).
- **Gemini 4 Neon leads on script all-pass rate and GPT-6.3 Astra leads on evaluation pass rate** – at `high` effort Neon leads `88/96` against Astra's `86/96` (`87/96` excluding Day 03 trailing blank lines, `99.06%` evaluations), while Opus 5.6 drops to `77/96`.
- **Refactoring regressions concentrate in Claude Opus 5.6** – across all `420` non-initial scripts, `32` fixed prior failures and `23` introduced new ones (adding `115` failing case evaluations while removing `97`, from `291` to `309`), with Opus 5.6 causing `14` of the `23` regressions (`60.9%`), including the archive's sole Tier 1 worked-example failure on Day 12.
- **Speed did not require trading away generality** – the fastest high-effort scripts on Days 10 (`34.74 ms`, `44/44`) and 12 (`8.30 ms`, `20/20`) and the fastest self-refactored `high` script on Day 09 (`13.79 ms`, `46/46`) all passed 100% of cases.

The [full generality audit write-up](2026/GENERALITY.md) covers the methodology, sensitivity analysis, paired phase transitions, speed-versus-generality findings, and every failing script.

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
├── SWAP.md                 # Cross-model starting-code swap experiment
├── GENERALITY.md           # Generality audit across 564 scripts
└── day_01/
    ├── problem.txt         # Not in git, see below
    ├── input.txt           # Not in git, see below
    ├── results.json        # Metrics for every model and effort
    └── claude_opus_5_6/
        └── high/
            ├── initial.py
            ├── refactored.py
            ├── refactored_2.py       # Repeat runs (high only)
            ├── refactored_3.py       # Repeat runs (high only)
            ├── refactored_from_*.py     # Cross-model swap runs (high only)
            ├── maintainable.py          # Unguarded maintainability ablation
            └── maintainable_guarded.py  # Guarded maintainability ablation (high only)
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
