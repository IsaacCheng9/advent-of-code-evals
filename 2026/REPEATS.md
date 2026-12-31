# 2026 Repeat-Run Experiment

The main leaderboard uses one refactoring run per day, so a gap between two models could come from luck. To measure that, Gemini 4 Neon, GPT-6.3 Astra, and Claude Opus 5.6 each refactored the same starting code two more times at `high` effort. See the [main README](../README.md) for the leaderboard and how the benchmark works.

## Summary

- Neon had the fastest geomean in all three runs
- One run can't reliably rank Opus 5.6 against Astra: Astra won the first, Opus 5.6 won the second, and the third was nearly level
- Opus 5.6 varied the most, and its original leaderboard run was unusually slow
- Code length barely changed between runs, so Neon's much longer code is a consistent habit

## Setup

Each model repeated the refactor twice on each of the 12 days, giving 72 new runs. Every repeat started from the model's own `initial.py` and used the standard refactoring prompt.

- **Files** – the original run is `refactored.py`, and the repeats are `refactored_2.py` and `refactored_3.py` in the same folder
- **Checks** – all 72 repeats gave the correct answers
- **Timing** – the repeats were timed one at a time, after every agent had finished

## Results

'Geomean' is the geometric mean of the 12 daily runtimes. 'Typical spread' divides the slowest run by the fastest on each day, then takes the median day, so 1.00x would mean no variation on a typical day.

| Model (`high`) | Geomean (Run 1) | Geomean (Run 2) | Geomean (Run 3) | Geomean (All Runs) | Typical Spread (All Runs) | Typical Spread (Runs 2 and 3) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | 1.24 ms | 1.37 ms | 1.43 ms | 1.34 ms | 1.21x | 1.12x |
| GPT-6.3 Astra | 1.86 ms | 2.12 ms | 2.04 ms | 2.00 ms | 1.23x | 1.10x |
| Claude Opus 5.6 | 3.20 ms | 1.76 ms | 2.06 ms | 2.26 ms | 1.90x | 1.46x |

| Model (`high`) | Lines (Run 1) | Lines (Run 2) | Lines (Run 3) |
| --- | ---: | ---: | ---: |
| Gemini 4 Neon | 3,643 | 3,420 | 3,470 |
| GPT-6.3 Astra | 970 | 876 | 934 |
| Claude Opus 5.6 | 1,256 | 1,216 | 1,309 |

### Neon's Lead Held Up

Neon had the lowest geomean in every run. It beat Astra on 11, 10, and 10 of the 12 days, and Opus 5.6 on 12, eight, and nine.

Each model's total line count stayed within 11% across its three runs. Neon wrote 3.7x to 3.9x as many lines as Astra every time.

### Opus 5.6 and Astra Are Too Close to Rank

Astra was faster on all 12 days in the first run. Opus 5.6 was faster on seven days in the second and four in the third. Their fastest-to-slowest ranges overlapped on nine of the 12 days.

### Opus 5.6 Varied Most

The original run was Opus 5.6's slowest on 11 of the 12 days, against three of 12 for both Neon and Astra. Even without that run, its typical spread was the largest of the three.

Some of its speed came from assuming more about the puzzle input:

- **Day 9** – run 2 dropped the search it used when simple deduction got stuck, so it raises a `ValueError` on puzzles that need one
- **Day 12** – runs 2 and 3 assumed rooms only connect through doors in the middle of a wall, and the slowest run took 7.79x as long as the fastest

The [generality audit](GENERALITY.md) tests these assumptions across every script.

## What This Means for the Leaderboard

Single-run gaps between models, or between effort levels of one model, can be noise. Opus 5.6 shows this best:

- **Against its own `xhigh` run** – both `high` repeats had a lower geomean than the single `xhigh` run (2.66 ms), and were faster on 12 and nine of the 12 days
- **Against Opus 5.5** – at `high`, the original run beat Opus 5.5 on seven of the 12 days, and the repeats beat it on 11 and 10

Opus 5.6 also leads Opus 5.5 at the other two effort levels, but the `xhigh` lead is fragile. Opus 5.6 was faster on nine of the 12 days at `medium`, but only four at `xhigh`. Without Days 11 and 12, Opus 5.5 would lead at `xhigh`, with a geomean of 1.82 ms against 2.40 ms.

The table below counts the days on which each model's leaderboard run was faster at `xhigh` than at `medium`. The other effort levels weren't repeated, so these are single runs too.

| Model | Days Faster at `xhigh` Than `medium` |
| --- | ---: |
| Gemini 4 Neon | 12/12 |
| Claude Opus 5.5 | 11/12 |
| GPT-6.3 Astra | 9/12 |
| Claude Opus 5.6 | 3/12 |

## Caveats

- **Three runs is still a small sample** – it shows that results vary, but doesn't pin down how much
- **Refactoring times aren't comparable** – 32 of the 72 repeats lost time to API errors or stalled connections, recorded under `notes` in `results.json`. The original runs weren't checked for this. Code runtimes aren't affected, because the scripts were timed separately.

## Per-Day Results

Each cell shows the runtime in milliseconds for runs 1, 2, and 3.

| Day | Gemini 4 Neon | GPT-6.3 Astra | Claude Opus 5.6 |
| --- | ---: | ---: | ---: |
| 01 | 0.17 / 0.19 / 0.17 | 0.18 / 0.17 / 0.17 | 0.18 / 0.17 / 0.17 |
| 02 | 0.011 / 0.012 / 0.011 | 0.021 / 0.021 / 0.020 | 0.057 / 0.025 / 0.036 |
| 03 | 6.67 / 7.06 / 10.68 | 8.71 / 10.93 / 10.85 | 13.74 / 8.26 / 12.49 |
| 04 | 1.51 / 1.52 / 2.60 | 1.60 / 3.71 / 2.13 | 4.58 / 3.17 / 3.23 |
| 05 | 2.17 / 2.55 / 2.26 | 4.65 / 4.93 / 4.78 | 5.65 / 5.34 / 5.27 |
| 06 | 1.96 / 1.87 / 1.88 | 2.13 / 2.31 / 1.93 | 3.99 / 1.86 / 2.70 |
| 07 | 2.34 / 1.88 / 2.30 | 2.49 / 2.57 / 2.21 | 4.35 / 2.98 / 1.47 |
| 08 | 0.011 / 0.008 / 0.008 | 0.011 / 0.009 / 0.008 | 0.018 / 0.016 / 0.016 |
| 09 | 13.79 / 15.65 / 16.06 | 22.68 / 19.59 / 22.70 | 50.44 / 15.99 / 25.57 |
| 10 | 47.44 / 47.79 / 41.53 | 84.64 / 167.18 / 174.10 | 216.25 / 102.89 / 109.80 |
| 11 | 0.82 / 1.10 / 0.92 | 0.92 / 0.67 / 1.42 | 1.30 / 1.09 / 1.85 |
| 12 | 11.52 / 28.79 / 30.77 | 66.40 / 101.42 / 66.64 | 70.39 / 9.03 / 13.40 |
