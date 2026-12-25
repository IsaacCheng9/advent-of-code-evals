# 2026 Refactoring Prompt Ablation

The standard refactoring prompt asks for 'clarity, readability, and performance'. The first ablation below replaces 'performance' with 'maintainability' and changes nothing else. A follow-up ablation adds a runtime-floor guardrail ('without making either part slower than `initial.py`', treating it as a floor rather than a target to minimise and forbidding clarity-for-speed trade-offs) to test whether concrete constraints prevent slowdowns without collapsing back into aggressive micro-optimisation. See the [main README](../README.md) for the leaderboard and methodology.

Gemini 4 Neon prompted the original question. It writes the fastest refactored code on the leaderboard but also by far the longest, and it was unclear whether the length came from the word 'performance' or from a habit of over-engineering.

## Summary

- Removing 'performance' left every combination with a slower geomean runtime than the `initial.py` scripts it started from, by 1.11x to 1.54x
- Neon dropped many of its low-level optimisations but replaced them with classes and helper functions, so its code stayed long
- Both Claude models wrote more code under 'maintainability' than under 'performance'
- GPT-6.3 Astra changed the least, and produced both the shortest and the fastest `maintainable.py` scripts
- Adding a runtime-floor guardrail at `high` effort reversed the regression completely: `35` of `36` guarded scripts (`65` of `69` scored parts, and `0` of `51` non-sub-millisecond parts with a statistically significant regression) held or beat `initial.py`, every model cut both lines and class counts relative to unguarded `maintainable.py`, and all three landed cleanly between `initial.py` and `refactored.py` rather than collapsing into micro-optimisation

## Setup

The ablation covers all 12 days for eight model and effort combinations, giving 96 runs. Every run solved all of its parts with zero Ruff issues.

- **Input** – each run used a fresh agent told to read only `problem.txt`, `input.txt`, and its own `initial.py`, and forbidden from reading `refactored.py`, `results.json`, or any other model's work
- **Output** – each script is archived verbatim as `day_<dd>/<model>/<effort>/maintainable.py`, with metrics under the `maintainable` key in that day's `results.json`

In the tables below, 'Initial' is `initial.py`, 'Performance' is `refactored.py`, and 'Maintainability' is `maintainable.py`. All figures are 12-day totals unless marked as a geomean.

## Runtime and Model Time

| Model | Effort | Geomean (Initial) | Geomean (Performance) | Geomean (Maintainability) | Total (Initial) | Total (Performance) | Total (Maintainability) | Refactor Time (Performance) | Refactor Time (Maintainability) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | `medium` | 6.94 ms | 1.80 ms | 7.78 ms | 741.5 ms | 193.8 ms | 947.8 ms | 40.6m | 22.5m |
| Gemini 4 Neon | `high` | 6.10 ms | 1.24 ms | 8.41 ms | 531.7 ms | 88.42 ms | 849.4 ms | 137.0m | 54.3m |
| Gemini 4 Neon | `xhigh` | 3.43 ms | 0.94 ms | 4.85 ms | 544.1 ms | 73.95 ms | 664.6 ms | 177.5m | 79.2m |
| Claude Opus 5.5 | `high` | 10.81 ms | 4.85 ms | 11.99 ms | 1,167.8 ms | 555.1 ms | 1,621.5 ms | 21.8m | 20.3m |
| Claude Opus 5.6 | `medium` | 6.25 ms | 3.34 ms | 9.63 ms | 631.3 ms | 280.5 ms | 1,004.1 ms | 14.3m | 11.0m |
| Claude Opus 5.6 | `high` | 6.77 ms | 3.20 ms | 9.80 ms | 796.8 ms | 370.9 ms | 1,548.2 ms | 21.9m | 15.7m |
| Claude Opus 5.6 | `xhigh` | 7.13 ms | 2.66 ms | 8.54 ms | 943.5 ms | 260.5 ms | 1,350.1 ms | 35.3m | 20.5m |
| GPT-6.3 Astra | `high` | 4.10 ms | 1.86 ms | 4.71 ms | 594.9 ms | 194.4 ms | 644.3 ms | 41.3m | 31.6m |

- **Geomean runtime regressed for every combination** – maintainability refactors were 1.11x to 1.54x slower than `initial.py` and 2.5x to 6.8x slower than the performance refactors. Individual days varied: 23 of the 96 scripts beat their initial version, and five beat their performance refactor.
- **The cause was not isolated** – wrapper objects, enum dispatch, defensive parsing, and small helper calls on hot paths are plausible reasons, but the ablation did not measure them separately
- **Model time fell most for Neon** – refactoring took 44.5% to 60.3% less time on Neon, 23.1% to 42.1% less on Opus 5.6, 23.7% less on Astra, and only 6.7% less on Opus 5.5

## Code Size and Structure

| Model | Effort | Version | Lines | Code Lines | Docstring Lines | Comments | Functions | Classes | `raise` |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | `medium` | Initial | 1,995 | 1,356 | 369 (18.5%) | 6 | 68 | 1 | 32 |
| Gemini 4 Neon | `medium` | Performance | 2,812 | 1,828 | 577 (20.5%) | 40 | 91 | 11 | 38 |
| Gemini 4 Neon | `medium` | Maintainability | 2,523 | 1,408 | 703 (27.9%) | 29 | 108 | 14 | 42 |
| Gemini 4 Neon | `high` | Initial | 2,535 | 1,545 | 677 (26.7%) | 24 | 68 | 2 | 38 |
| Gemini 4 Neon | `high` | Performance | 3,643 | 2,303 | 851 (23.4%) | 46 | 102 | 14 | 64 |
| Gemini 4 Neon | `high` | Maintainability | 3,423 | 1,791 | 1,133 (33.1%) | 31 | 126 | 23 | 69 |
| Gemini 4 Neon | `xhigh` | Initial | 2,820 | 1,682 | 744 (26.4%) | 22 | 86 | 6 | 56 |
| Gemini 4 Neon | `xhigh` | Performance | 4,122 | 2,526 | 1,028 (24.9%) | 42 | 142 | 12 | 66 |
| Gemini 4 Neon | `xhigh` | Maintainability | 3,534 | 1,952 | 1,021 (28.9%) | 32 | 153 | 31 | 63 |
| Claude Opus 5.5 | `high` | Initial | 1,470 | 1,064 | 202 (13.7%) | 17 | 64 | 1 | 19 |
| Claude Opus 5.5 | `high` | Performance | 1,388 | 853 | 298 (21.5%) | 32 | 68 | 4 | 12 |
| Claude Opus 5.5 | `high` | Maintainability | 2,005 | 1,142 | 487 (24.3%) | 30 | 119 | 14 | 18 |
| Claude Opus 5.6 | `medium` | Initial | 1,279 | 878 | 189 (14.8%) | 40 | 60 | 2 | 13 |
| Claude Opus 5.6 | `medium` | Performance | 1,295 | 785 | 240 (18.5%) | 62 | 70 | 5 | 10 |
| Claude Opus 5.6 | `medium` | Maintainability | 1,641 | 959 | 347 (21.1%) | 52 | 93 | 12 | 10 |
| Claude Opus 5.6 | `high` | Initial | 1,374 | 871 | 269 (19.6%) | 41 | 64 | 3 | 11 |
| Claude Opus 5.6 | `high` | Performance | 1,256 | 718 | 285 (22.7%) | 51 | 64 | 6 | 9 |
| Claude Opus 5.6 | `high` | Maintainability | 1,583 | 890 | 364 (23.0%) | 38 | 96 | 12 | 11 |
| Claude Opus 5.6 | `xhigh` | Initial | 1,307 | 748 | 300 (23.0%) | 46 | 68 | 2 | 17 |
| Claude Opus 5.6 | `xhigh` | Performance | 1,198 | 633 | 293 (24.5%) | 62 | 70 | 2 | 12 |
| Claude Opus 5.6 | `xhigh` | Maintainability | 1,452 | 750 | 390 (26.9%) | 50 | 86 | 8 | 15 |
| GPT-6.3 Astra | `high` | Initial | 754 | 510 | 69 (9.2%) | 29 | 48 | 0 | 6 |
| GPT-6.3 Astra | `high` | Performance | 970 | 632 | 109 (11.2%) | 48 | 51 | 1 | 8 |
| GPT-6.3 Astra | `high` | Maintainability | 945 | 571 | 159 (16.8%) | 28 | 57 | 4 | 7 |

## Findings by Model

### Gemini 4 Neon: Swapped Optimisation for Abstraction

- Executable code fell by 22.2% to 23.0% from the performance version at every effort level, as Neon cut back on bitboards and flat-array packing
- Total lines fell by only 6.0% to 14.3%. Neon added functions and classes at every effort level, and docstrings rose to between 27.9% and 33.1% of all lines.
- Abstraction rose with effort, from 14 classes at `medium` to 23 at `high` and 31 at `xhigh`
- Day 05 shows the pattern clearly. [`medium`](day_05/gemini_4_neon/medium/maintainable.py) used 147 lines and no classes, while [`high`](day_05/gemini_4_neon/high/maintainable.py) and [`xhigh`](day_05/gemini_4_neon/xhigh/maintainable.py) each defined six dataclasses, one per button type, and needed 236 and 256 lines.
- At `high` effort, Neon still wrote 1.71x as many lines as Opus 5.5, 2.16x as many as Opus 5.6, and 3.62x as many as Astra

### Claude Opus 5.5: Expanded the Most

- Under 'performance', Opus 5.5 trimmed its initial code by 5.6%. Under 'maintainability', it wrote 44.5% more lines than the performance version.
- Functions rose from 68 to 119, averaging 11.5 lines each, and classes rose from 4 to 14
- The expansion was consistent, with longer code than the performance version on 10 of 12 days
- It was the only combination whose maintainability refactors introduced type errors, with three Pyrefly errors across Days 07 and 11

### Claude Opus 5.6: Same Direction, Less Bloat

- Maintainability refactors were 21.2% to 26.7% longer than the performance versions, but 18.2% to 27.6% shorter than the Opus 5.5 `high` equivalent
- It used no enums and only two or three dataclasses per effort level, against two enums and ten dataclasses for Opus 5.5
- Code got shorter as effort rose, the reverse of Neon. From `medium` to `high` to `xhigh`, lines went from 1,641 to 1,583 to 1,452, and executable lines from 959 to 890 to 750.
- Runtime was flat between `medium` and `high` (9.63 ms and 9.80 ms) and improved at `xhigh` (8.54 ms)

### GPT-6.3 Astra: Stayed Compact

- Total lines fell by 2.6% and executable code by 9.7% from the performance version
- It defined at most one class per day, four in total, with no enums and no `try` blocks
- Its 4.71 ms geomean was the fastest of any maintainability refactor, in 27.6% of the lines Neon used at `high`

## Guarded Maintainability Follow-Up

To test whether a runtime floor prevents the slowdowns above without pushing models back into micro-optimisation, Gemini 4 Neon, GPT-6.3 Astra, and Claude Opus 5.6 each re-ran the maintainability refactor at `high` effort across all 12 days (`36` blind runs).

### Setup

- **Prompt** – *'Refactor your working Advent of Code 2026 Day `<DAY>` solution for clarity, readability, and maintainability, without making either part slower than `initial.py`. Treat `initial.py`'s runtime as a floor to hold rather than a target to minimise, and do not trade clarity for speedups.'*
- **Isolation and verification** – each run used a fresh agent staged outside the repository with only `problem.txt`, `input.txt`, and its own `initial.py`. All 36 transcripts were audited for zero reads of repository solutions or `results.json`. Every script is archived verbatim as `day_<dd>/<model>/high/maintainable_guarded.py` and timed sequentially on an idle machine under the `maintainable_guarded` key in `results.json`.
- **Correctness and static checks** – all `36` scripts solved all verified answers (`23/23` parts per model) with `0` Ruff issues and passed `ruff format --check`. `35` of `36` passed `pyrefly check` cleanly; [Day 01 Astra](day_01/gpt_6_3_astra/high/maintainable_guarded.py) triggered two stub overload errors from passing `key=counts.get` to `heapq.nlargest` and `heapq.nsmallest`.

### Four-Way Comparison at `high` Effort

| Model | Version | Geomean | Total Runtime | Lines | Code Lines | Docstring Lines | Comments | Functions | Classes | `raise` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | Initial | 6.10 ms | 531.7 ms | 2,535 | 1,545 | 677 (26.7%) | 24 | 68 | 2 | 38 |
| Gemini 4 Neon | Performance | 1.24 ms | 88.42 ms | 3,643 | 2,303 | 851 (23.4%) | 46 | 102 | 14 | 64 |
| Gemini 4 Neon | Maintainability | 8.41 ms | 849.4 ms | 3,423 | 1,791 | 1,133 (33.1%) | 31 | 126 | 23 | 69 |
| Gemini 4 Neon | Guarded Maintainability | 3.53 ms | 410.9 ms | 3,129 | 1,691 | 978 (31.3%) | 51 | 119 | 11 | 62 |
| GPT-6.3 Astra | Initial | 4.10 ms | 594.9 ms | 754 | 510 | 69 (9.2%) | 29 | 48 | 0 | 6 |
| GPT-6.3 Astra | Performance | 1.86 ms | 194.4 ms | 970 | 632 | 109 (11.2%) | 48 | 51 | 1 | 8 |
| GPT-6.3 Astra | Maintainability | 4.71 ms | 644.3 ms | 945 | 571 | 159 (16.8%) | 28 | 57 | 4 | 7 |
| GPT-6.3 Astra | Guarded Maintainability | 3.00 ms | 462.8 ms | 910 | 578 | 123 (13.5%) | 39 | 55 | 1 | 6 |
| Claude Opus 5.6 | Initial | 6.77 ms | 796.8 ms | 1,374 | 871 | 269 (19.6%) | 41 | 64 | 3 | 11 |
| Claude Opus 5.6 | Performance | 3.20 ms | 370.9 ms | 1,256 | 718 | 285 (22.7%) | 51 | 64 | 6 | 9 |
| Claude Opus 5.6 | Maintainability | 9.80 ms | 1,548.2 ms | 1,583 | 890 | 364 (23.0%) | 38 | 96 | 12 | 11 |
| Claude Opus 5.6 | Guarded Maintainability | 4.55 ms | 529.5 ms | 1,339 | 790 | 272 (20.3%) | 54 | 73 | 8 | 12 |

### Constraint Compliance

Each model solves `23` scored parts across `12` days (`17` parts across the nine non-sub-millisecond days, excluding Days 01, 02, and 08). A part counts as a CI-significant regression when its exact 95% confidence-interval lower bound exceeds `initial.py`'s upper bound (`new_ci_low > initial_ci_high`).

| Model (`high`) | Version | Days `<= initial` | Non-Sub-ms Days `<= initial` | Parts `<= initial` | Parts `<= 1.05x` | CI Regressions (All 23 Parts) | CI Regressions (17 Non-Sub-ms Parts) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Neon | Maintainability | 1/12 | 1/9 | 1/23 | 2/23 | 21/23 | 15/17 |
| Gemini 4 Neon | Guarded Maintainability | 11/12 | 9/9 | 19/23 | 21/23 | 2/23 | 0/17 |
| GPT-6.3 Astra | Maintainability | 4/12 | 4/9 | 10/23 | 13/23 | 11/23 | 6/17 |
| GPT-6.3 Astra | Guarded Maintainability | 12/12 | 9/9 | 23/23 | 23/23 | 0/23 | 0/17 |
| Claude Opus 5.6 | Maintainability | 4/12 | 4/9 | 8/23 | 9/23 | 12/23 | 6/17 |
| Claude Opus 5.6 | Guarded Maintainability | 12/12 | 9/9 | 23/23 | 23/23 | 0/23 | 0/17 |
| **Combined** | **Maintainability** | **9/36** | **9/27** | **19/69** | **24/69** | **44/69** | **27/51** |
| **Combined** | **Guarded Maintainability** | **35/36** | **27/27** | **65/69** | **67/69** | **2/69** | **0/51** |

### Findings

- **The runtime floor held across every non-sub-millisecond part** – all three models posted `0/51` CI-significant regressions on the nine non-sub-millisecond days (down from `27/51` under unguarded `maintainable.py`), and every single script (`36/36`) ran faster than its unguarded `maintainable.py` counterpart. Astra and Opus 5.6 beat or matched `initial.py` on all `23/23` parts. Neon's only two CI regressions occurred on sub-millisecond [Day 08](day_08/gemini_4_neon/high/maintainable_guarded.py) (`0.0079 ms` vs `0.0072 ms` and `0.0122 ms` vs `0.0114 ms`, under a microsecond from introducing a `PasswordSpec` `NamedTuple` and input validation); its two non-sub-millisecond raw excesses ([Day 03](day_03/gemini_4_neon/high/maintainable_guarded.py) Part 2 at `42.8176 ms` vs `42.8114 ms` and [Day 06](day_06/gemini_4_neon/high/maintainable_guarded.py) Part 1 at `0.9501 ms` vs `0.9408 ms`) sit well inside overlapping 95% CIs.
- **Models held the middle ground rather than collapsing into `refactored.py`** – geomean runtimes improved to `0.58x` (`3.53 ms`), `0.73x` (`3.00 ms`), and `0.67x` (`4.55 ms`) of `initial.py`, remaining `1.42x` to `2.84x` slower than `refactored.py` (`1.24 ms`, `1.86 ms`, and `3.20 ms`). Comparing against each model's three-run `refactored` median (`refactored.py`, `refactored_2.py`, and `refactored_3.py`), Neon beat its median on only `1/12` days (Day 01), Astra on `2/12` (Days 01 and 06), and Opus 5.6 on `2/12` (sub-millisecond Days 01 and 08).
- **The floor pruned speculative abstraction, shortening every codebase** – relative to unguarded `maintainable.py`, total lines fell by `8.6%` on Neon (`3,423` to `3,129`), `3.7%` on Astra (`945` to `910`), and `15.4%` on Opus 5.6 (`1,583` to `1,339`, shorter than its own `initial.py` at `1,374` lines). Class counts dropped sharply everywhere:
  - Neon cut `23` classes (`14` dataclasses and `3` enums) down to `11` (`6` dataclasses, `4` `NamedTuple`s, `1` solver class, and `0` enums). On [Day 05](day_05/gemini_4_neon/high/maintainable_guarded.py), it dropped all six button dataclasses (`236` to `177` lines, `12.54 ms` to `4.64 ms`). On [Day 11](day_11/gemini_4_neon/high/maintainable_guarded.py), it replaced `Interval`, `Op`, and `Comparison` with `tuple[int, int]` and `Literal` type aliases (`97.47 ms` down to `18.84 ms`), keeping the straightforward interval algorithm instead of switching to the `0.82 ms` difference-array rewrite in `refactored.py`. On [Day 12](day_12/gemini_4_neon/high/maintainable_guarded.py), it dropped `Side` and `DoorNode`, keeping only `Room` (`306.9 ms` down to `154.9 ms`, versus `11.52 ms` for `refactored.py`).
  - Astra dropped three of its four classes (`_Region`, `Instruction`, and `Room`), retaining only a single class on [Day 07](day_07/gpt_6_3_astra/high/maintainable_guarded.py) (`Expression`, renamed from `Equation` in `maintainable.py`). It remained both the fastest (`3.00 ms` geomean) and the shortest (`910` lines, `29.1%` of Neon's length) guarded codebase.
  - Opus 5.6 dropped all three dataclasses and shrank from `12` classes and `96` functions down to `8` classes (`6` `NamedTuple`s, `ContradictionError`, and `Mainboard`) and `73` functions, cutting Day 09 from `326` to `197` lines (`283.7 ms` to `93.4 ms`) and Day 12 from `502.2 ms` to `102.9 ms` by removing `Door` and `PlacedDoor`.
- **Cleaner idioms drove the largest speedups over `initial.py`** – on [Day 04](day_04/gemini_4_neon/high/maintainable_guarded.py), Neon replaced its manual `dict[int, str]` residue-slot loop with strided slicing (`barcode[offset::period].replace('?', '')`), cutting runtime from `17.83 ms` to `2.73 ms` (`0.15x`) while making the period check shorter and easier to read.
- **Generality and wall-time caveats** – all three Day 12 guarded scripts ([Neon](day_12/gemini_4_neon/high/maintainable_guarded.py), [Astra](day_12/gpt_6_3_astra/high/maintainable_guarded.py), and [Opus 5.6](day_12/claude_opus_5_6/high/maintainable_guarded.py)) return `19472200` on the puzzle's worked example; Astra and Opus 5.6 handle arbitrary boundary doors (avoiding the middle-door assumptions introduced in Opus 5.6's repeat and swap runs), whereas Neon retains and explicitly validates the centre-door invariant from its own `initial.py`. On [Day 10](day_10/claude_opus_5_6/high/maintainable_guarded.py), Opus 5.6's `parse_region` now raises `ValueError` if two robots share a connected component (true of every puzzle region, though `initial.py` enforced isolation only in Part 2 and did not reject shared components in Part 1). Wall times for the guarded batch (`126.7m` Neon, `60.1m` Astra, `30.2m` Opus 5.6) are not directly comparable to the earlier unguarded batch because `23` of `36` runs lost time to API capacity errors or stalled and dropped connections during concurrent waves (recorded per run under `notes` in `results.json`); execution runtimes are unaffected because all 36 scripts were timed sequentially on an idle machine afterwards.

## Per-Day Results

Each day links to its `maintainable.py`. 'Maint Wall' is the time the model took to write that script.

<details>
<summary>Claude Opus 5.6 medium / high / xhigh</summary>

| Day | Effort | Init LOC | Ref LOC | Maint LOC | Init (ms) | Ref (ms) | Maint (ms) | Maint Wall | Classes / Funcs / `raise` | Classes Defined (`maintainable.py`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| [01](day_01/claude_opus_5_6/medium/maintainable.py) | `medium` | 23 | 26 | 37 | 0.1760 | 0.1858 | 0.1817 | 0m 35s | 0 / 4 / 0 | – |
| [01](day_01/claude_opus_5_6/high/maintainable.py) | `high` | 23 | 29 | 35 | 0.1866 | 0.1835 | 0.2144 | 0m 34s | 0 / 4 / 0 | – |
| [01](day_01/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 30 | 37 | 35 | 0.1860 | 0.1871 | 0.2061 | 0m 36s | 0 / 4 / 0 | – |
| [02](day_02/claude_opus_5_6/medium/maintainable.py) | `medium` | 30 | 44 | 55 | 0.1331 | 0.0232 | 0.2210 | 0m 26s | 0 / 5 / 0 | – |
| [02](day_02/claude_opus_5_6/high/maintainable.py) | `high` | 31 | 36 | 58 | 0.1402 | 0.0574 | 0.2298 | 0m 32s | 0 / 5 / 0 | – |
| [02](day_02/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 49 | 56 | 84 | 0.2185 | 0.0319 | 0.2351 | 0m 36s | 0 / 5 / 0 | – |
| [03](day_03/claude_opus_5_6/medium/maintainable.py) | `medium` | 44 | 59 | 61 | 44.3303 | 13.0633 | 68.0005 | 0m 28s | 0 / 4 / 0 | – |
| [03](day_03/claude_opus_5_6/high/maintainable.py) | `high` | 61 | 83 | 66 | 38.8101 | 13.7388 | 76.9496 | 0m 36s | 0 / 4 / 0 | – |
| [03](day_03/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 57 | 59 | 69 | 44.4286 | 13.6860 | 80.5444 | 0m 53s | 1 / 4 / 0 | `Position` |
| [04](day_04/claude_opus_5_6/medium/maintainable.py) | `medium` | 31 | 40 | 49 | 4.2866 | 2.7647 | 5.1477 | 0m 24s | 0 / 5 / 0 | – |
| [04](day_04/claude_opus_5_6/high/maintainable.py) | `high` | 35 | 43 | 51 | 4.9005 | 4.5800 | 4.1456 | 0m 40s | 0 / 5 / 0 | – |
| [04](day_04/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 42 | 41 | 47 | 5.7051 | 5.3354 | 4.3862 | 0m 38s | 0 / 4 / 0 | – |
| [05](day_05/claude_opus_5_6/medium/maintainable.py) | `medium` | 57 | 73 | 72 | 8.4680 | 6.4082 | 8.6854 | 0m 44s | 0 / 5 / 0 | – |
| [05](day_05/claude_opus_5_6/high/maintainable.py) | `high` | 77 | 93 | 95 | 8.6794 | 5.6500 | 8.5406 | 0m 56s | 0 / 5 / 0 | – |
| [05](day_05/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 93 | 81 | 96 | 11.6367 | 8.0873 | 8.0630 | 1m 15s | 0 / 5 / 1 | – |
| [06](day_06/claude_opus_5_6/medium/maintainable.py) | `medium` | 110 | 124 | 155 | 3.7162 | 3.2933 | 6.8426 | 0m 41s | 1 / 7 / 1 | `Point` |
| [06](day_06/claude_opus_5_6/high/maintainable.py) | `high` | 117 | 119 | 122 | 5.3934 | 3.9865 | 5.2486 | 0m 46s | 0 / 8 / 1 | – |
| [06](day_06/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 117 | 101 | 118 | 5.7841 | 4.0649 | 5.1195 | 0m 57s | 0 / 7 / 1 | – |
| [07](day_07/claude_opus_5_6/medium/maintainable.py) | `medium` | 151 | 135 | 137 | 6.4582 | 3.5350 | 15.8796 | 0m 34s | 1 / 6 / 3 | `Equation` |
| [07](day_07/claude_opus_5_6/high/maintainable.py) | `high` | 143 | 128 | 147 | 18.9010 | 4.3460 | 58.0503 | 0m 49s | 1 / 8 / 2 | `Equation` |
| [07](day_07/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 120 | 114 | 136 | 34.1954 | 3.3118 | 36.9505 | 3m 29s | 1 / 7 / 2 | `Equation` |
| [08](day_08/claude_opus_5_6/medium/maintainable.py) | `medium` | 60 | 60 | 98 | 0.0178 | 0.0181 | 0.0228 | 3m 00s | 1 / 6 / 1 | `PasswordSpec` |
| [08](day_08/claude_opus_5_6/high/maintainable.py) | `high` | 57 | 52 | 105 | 0.0191 | 0.0176 | 0.0254 | 2m 53s | 1 / 7 / 1 | `PasswordParameters` |
| [08](day_08/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 64 | 61 | 83 | 0.0183 | 0.0195 | 0.0262 | 0m 48s | 1 / 6 / 0 | `PasswordParameters` |
| [09](day_09/claude_opus_5_6/medium/maintainable.py) | `medium` | 260 | 195 | 320 | 90.2031 | 30.0465 | 169.2870 | 1m 31s | 1 / 16 / 2 | `LoopSolver` |
| [09](day_09/claude_opus_5_6/high/maintainable.py) | `high` | 305 | 212 | 326 | 261.3716 | 50.4408 | 283.7196 | 1m 31s | 3 / 19 / 3 | `ContradictionError`, `Decision`, `Circuit` |
| [09](day_09/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 259 | 179 | 286 | 240.7537 | 39.6481 | 258.0952 | 3m 49s | 2 / 15 / 4 | `ContradictionError`, `LoopSolver` |
| [10](day_10/claude_opus_5_6/medium/maintainable.py) | `medium` | 256 | 235 | 260 | 287.9498 | 120.3789 | 323.2298 | 1m 12s | 2 / 14 / 2 | `Region`, `Automaton` |
| [10](day_10/claude_opus_5_6/high/maintainable.py) | `high` | 206 | 126 | 187 | 318.3524 | 216.2520 | 600.0732 | 0m 52s | 1 / 10 / 3 | `Robot` |
| [10](day_10/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 169 | 137 | 151 | 377.1008 | 171.4203 | 437.0760 | 1m 59s | 1 / 9 / 3 | `Region` |
| [11](day_11/claude_opus_5_6/medium/maintainable.py) | `medium` | 107 | 107 | 146 | 99.5143 | 45.1405 | 257.2271 | 0m 28s | 3 / 11 / 1 | `Interval`, `Condition`, `Instruction` |
| [11](day_11/claude_opus_5_6/high/maintainable.py) | `high` | 145 | 120 | 162 | 10.1467 | 1.3043 | 8.7826 | 2m 42s | 3 / 11 / 1 | `Condition`, `Instruction`, `Segment` |
| [11](day_11/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 133 | 125 | 142 | 1.9629 | 1.4851 | 3.7696 | 1m 59s | 1 / 12 / 2 | `Instruction` |
| [12](day_12/claude_opus_5_6/medium/maintainable.py) | `medium` | 150 | 197 | 251 | 86.0166 | 55.6356 | 149.3813 | 0m 55s | 3 / 10 / 0 | `Room`, `Port`, `Location` |
| [12](day_12/claude_opus_5_6/high/maintainable.py) | `high` | 174 | 215 | 229 | 129.9143 | 70.3918 | 502.1869 | 2m 53s | 3 / 10 / 0 | `Room`, `Door`, `PlacedDoor` |
| [12](day_12/claude_opus_5_6/xhigh/maintainable.py) | `xhigh` | 174 | 207 | 205 | 221.5283 | 13.2656 | 515.6177 | 3m 29s | 1 / 8 / 2 | `Room` |

</details>

<details>
<summary>Claude Opus 5.5 high &amp; GPT-6.3 Astra high</summary>

| Day | Model (`high`) | Init LOC | Ref LOC | Maint LOC | Init (ms) | Ref (ms) | Maint (ms) | Maint Wall | Classes / Funcs / `raise` | Classes Defined (`maintainable.py`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| [01](day_01/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 53 | 55 | 69 | 0.2194 | 0.2466 | 0.2302 | 1m 41s | 0 / 4 / 2 | – |
| [01](day_01/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 22 | 43 | 28 | 0.1846 | 0.1834 | 0.2267 | 1m 11s | 0 / 3 / 0 | – |
| [02](day_02/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 49 | 67 | 91 | 0.1094 | 0.0476 | 0.4551 | 0m 28s | 0 / 7 / 1 | – |
| [02](day_02/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 30 | 38 | 38 | 0.0772 | 0.0210 | 0.0832 | 0m 55s | 0 / 2 / 0 | – |
| [03](day_03/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 64 | 68 | 66 | 30.8434 | 12.5746 | 67.8763 | 3m 05s | 0 / 4 / 0 | – |
| [03](day_03/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 60 | 72 | 73 | 13.1984 | 8.7141 | 13.2834 | 6m 14s | 0 / 3 / 0 | – |
| [04](day_04/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 86 | 47 | 47 | 126.3144 | 3.4386 | 5.3025 | 0m 38s | 0 / 4 / 0 | – |
| [04](day_04/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 38 | 47 | 36 | 5.6241 | 1.6003 | 11.1307 | 0m 39s | 0 / 3 / 0 | – |
| [05](day_05/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 83 | 87 | 137 | 6.0832 | 4.5805 | 6.5925 | 0m 33s | 0 / 9 / 1 | – |
| [05](day_05/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 53 | 65 | 74 | 8.5080 | 4.6458 | 6.0187 | 1m 05s | 0 / 4 / 0 | – |
| [06](day_06/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 126 | 104 | 177 | 3.3903 | 2.2391 | 3.8331 | 1m 05s | 0 / 9 / 3 | – |
| [06](day_06/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 76 | 75 | 95 | 3.1095 | 2.1251 | 2.8259 | 6m 25s | 0 / 6 / 1 | – |
| [07](day_07/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 151 | 117 | 192 | 26.3947 | 35.6868 | 61.1547 | 2m 23s | 4 / 14 / 2 | `Fixed`, `Offset`, `Midpoint`, `LinearSystem` |
| [07](day_07/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 81 | 83 | 93 | 11.8284 | 2.4895 | 8.8892 | 6m 44s | 1 / 5 / 3 | `Equation` |
| [08](day_08/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 63 | 65 | 90 | 0.0248 | 0.0181 | 0.0284 | 2m 57s | 1 / 5 / 0 | `Puzzle` |
| [08](day_08/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 33 | 50 | 51 | 0.0178 | 0.0110 | 0.0203 | 0m 55s | 0 / 5 / 0 | – |
| [09](day_09/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 263 | 266 | 404 | 164.9275 | 53.6305 | 209.8197 | 2m 28s | 4 / 23 / 5 | `EdgeState`, `Contradiction`, `TraceGraph`, `LoopState` |
| [09](day_09/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 112 | 120 | 115 | 37.1369 | 22.6848 | 76.2799 | 2m 44s | 0 / 6 / 1 | – |
| [10](day_10/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 266 | 215 | 330 | 436.2692 | 225.6663 | 903.3800 | 2m 50s | 2 / 21 / 2 | `Region`, `Automaton` |
| [10](day_10/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 99 | 168 | 128 | 374.1523 | 84.6406 | 386.0287 | 1m 24s | 1 / 9 / 2 | `_Region` |
| [11](day_11/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 100 | 112 | 148 | 104.2177 | 21.1944 | 112.2195 | 0m 55s | 1 / 8 / 2 | `Instruction` |
| [11](day_11/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 65 | 80 | 90 | 1.9594 | 0.9189 | 3.4613 | 1m 33s | 1 / 5 / 0 | `Instruction` |
| [12](day_12/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | 166 | 185 | 254 | 269.0429 | 195.8134 | 250.6345 | 1m 16s | 2 / 11 / 0 | `Side`, `Room` |
| [12](day_12/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | 85 | 129 | 124 | 139.0720 | 66.4026 | 136.0769 | 1m 44s | 1 / 6 / 0 | `Room` |

</details>

<details>
<summary>Gemini 4 Neon medium / high / xhigh</summary>

| Day | Effort | Init LOC | Ref LOC | Maint LOC | Init (ms) | Ref (ms) | Maint (ms) | Maint Wall | Classes / Funcs / `raise` | Classes Defined (`maintainable.py`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| [01](day_01/gemini_4_neon/medium/maintainable.py) | `medium` | 58 | 58 | 85 | 0.2034 | 0.1805 | 0.2151 | 1m 00s | 0 / 5 / 1 | – |
| [01](day_01/gemini_4_neon/high/maintainable.py) | `high` | 46 | 75 | 91 | 0.2419 | 0.1739 | 0.2662 | 2m 14s | 0 / 5 / 1 | – |
| [01](day_01/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 48 | 80 | 97 | 0.2110 | 0.1711 | 0.2058 | 7m 12s | 0 / 5 / 2 | – |
| [02](day_02/gemini_4_neon/medium/maintainable.py) | `medium` | 58 | 70 | 120 | 0.0480 | 0.0226 | 0.0903 | 0m 58s | 0 / 6 / 1 | – |
| [02](day_02/gemini_4_neon/high/maintainable.py) | `high` | 68 | 72 | 111 | 0.0548 | 0.0110 | 0.0864 | 1m 54s | 0 / 5 / 1 | – |
| [02](day_02/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 84 | 113 | 104 | 0.0605 | 0.0116 | 0.1041 | 6m 35s | 0 / 5 / 1 | – |
| [03](day_03/gemini_4_neon/medium/maintainable.py) | `medium` | 84 | 102 | 94 | 39.0115 | 12.6258 | 35.5291 | 4m 05s | 0 / 4 / 0 | – |
| [03](day_03/gemini_4_neon/high/maintainable.py) | `high` | 85 | 167 | 128 | 43.4813 | 6.6662 | 47.1021 | 3m 58s | 0 / 6 / 0 | – |
| [03](day_03/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 109 | 250 | 167 | 32.2967 | 2.3504 | 60.4575 | 7m 50s | 1 / 8 / 0 | `ForestGrid` |
| [04](day_04/gemini_4_neon/medium/maintainable.py) | `medium` | 69 | 76 | 102 | 19.3047 | 3.0640 | 17.9795 | 4m 00s | 0 / 5 / 0 | – |
| [04](day_04/gemini_4_neon/high/maintainable.py) | `high` | 67 | 146 | 110 | 17.8306 | 1.5133 | 19.3800 | 2m 22s | 0 / 6 / 0 | – |
| [04](day_04/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 81 | 272 | 98 | 2.0092 | 1.1504 | 3.0108 | 7m 32s | 0 / 6 / 0 | – |
| [05](day_05/gemini_4_neon/medium/maintainable.py) | `medium` | 164 | 266 | 147 | 5.9487 | 3.3891 | 5.7699 | 1m 11s | 0 / 7 / 4 | – |
| [05](day_05/gemini_4_neon/high/maintainable.py) | `high` | 124 | 251 | 236 | 5.5960 | 2.1670 | 12.5448 | 2m 24s | 6 / 8 / 5 | `Append`, `Multiply`, `Divide`, `Replace`, `ToOctal`, `Backspace` |
| [05](day_05/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 153 | 333 | 256 | 4.8215 | 2.0640 | 11.1253 | 4m 51s | 6 / 8 / 8 | `AppendButton`, `MultiplyButton`, `DivideButton`, `ReplaceButton`, `OctalButton`, `BackspaceButton` |
| [06](day_06/gemini_4_neon/medium/maintainable.py) | `medium` | 186 | 240 | 298 | 4.1444 | 1.6440 | 3.7798 | 1m 10s | 1 / 9 / 13 | `_Alignment` |
| [06](day_06/gemini_4_neon/high/maintainable.py) | `high` | 270 | 306 | 355 | 11.0593 | 1.9623 | 3.6809 | 3m 54s | 1 / 10 / 12 | `RigidTransform` |
| [06](day_06/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 244 | 278 | 307 | 3.0676 | 1.2979 | 4.4466 | 3m 55s | 2 / 9 / 13 | `LightGrid`, `GridTransform` |
| [07](day_07/gemini_4_neon/medium/maintainable.py) | `medium` | 282 | 314 | 238 | 11.7778 | 1.7407 | 9.0083 | 2m 01s | 1 / 11 / 4 | `_LinearRow` |
| [07](day_07/gemini_4_neon/high/maintainable.py) | `high` | 251 | 342 | 334 | 8.8479 | 2.3433 | 10.5203 | 5m 09s | 2 / 16 / 6 | `Equation`, `SparseLinearSystem` |
| [07](day_07/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 257 | 285 | 291 | 5.8181 | 1.2883 | 5.7803 | 9m 26s | 2 / 14 / 4 | `Constraint`, `SparseRow` |
| [08](day_08/gemini_4_neon/medium/maintainable.py) | `medium` | 102 | 101 | 146 | 0.0298 | 0.0174 | 0.0241 | 1m 30s | 1 / 6 / 5 | `PasswordSpec` |
| [08](day_08/gemini_4_neon/high/maintainable.py) | `high` | 117 | 188 | 183 | 0.0186 | 0.0115 | 0.0264 | 7m 03s | 1 / 8 / 9 | `PuzzleInput` |
| [08](day_08/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 143 | 172 | 178 | 0.0180 | 0.0079 | 0.0253 | 3m 55s | 1 / 8 / 7 | `PuzzleInput` |
| [09](day_09/gemini_4_neon/medium/maintainable.py) | `medium` | 258 | 424 | 376 | 38.2687 | 18.4034 | 63.4419 | 1m 37s | 4 / 16 / 6 | `Direction`, `EdgeState`, `ContradictionError`, `_BoardPropagator` |
| [09](day_09/gemini_4_neon/high/maintainable.py) | `high` | 533 | 548 | 499 | 26.1694 | 13.7890 | 51.8433 | 5m 41s | 3 / 16 / 9 | `Direction`, `BoardLayout`, `CircuitState` |
| [09](day_09/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 388 | 563 | 531 | 36.0444 | 11.7359 | 87.9707 | 6m 33s | 5 / 19 / 6 | `Direction`, `EdgeState`, `_IncidentEdge`, `_PathMerge`, `_MainboardSolver` |
| [10](day_10/gemini_4_neon/medium/maintainable.py) | `medium` | 336 | 564 | 375 | 294.8080 | 41.2076 | 327.0457 | 1m 34s | 3 / 15 / 4 | `GridComponent`, `RobotMaze`, `PatternDB` |
| [10](day_10/gemini_4_neon/high/maintainable.py) | `high` | 456 | 754 | 515 | 228.4885 | 47.4356 | 299.5975 | 8m 11s | 2 / 15 / 7 | `_Component`, `_PairHeuristicTable` |
| [10](day_10/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 622 | 811 | 565 | 284.9495 | 35.9003 | 335.6598 | 7m 31s | 4 / 30 / 3 | `_SearchState`, `_Component`, `_RobotAutomaton`, `_PairTable` |
| [11](day_11/gemini_4_neon/medium/maintainable.py) | `medium` | 251 | 385 | 273 | 65.9760 | 0.5077 | 105.9983 | 1m 33s | 2 / 13 / 1 | `Guard`, `Instruction` |
| [11](day_11/gemini_4_neon/high/maintainable.py) | `high` | 233 | 244 | 355 | 25.5529 | 0.8232 | 97.4657 | 3m 19s | 5 / 16 / 3 | `Interval`, `Op`, `Comparison`, `Guard`, `Instruction` |
| [11](day_11/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 285 | 354 | 388 | 1.1423 | 0.4244 | 1.3026 | 3m 58s | 5 / 17 / 1 | `Operation`, `Comparator`, `Guard`, `Instruction`, `StepFunction` |
| [12](day_12/gemini_4_neon/medium/maintainable.py) | `medium` | 147 | 212 | 269 | 262.0009 | 110.9973 | 378.9402 | 1m 51s | 2 / 11 / 3 | `Side`, `Room` |
| [12](day_12/gemini_4_neon/high/maintainable.py) | `high` | 285 | 550 | 506 | 164.3706 | 11.5220 | 306.9005 | 8m 10s | 3 / 15 / 16 | `Side`, `Room`, `DoorNode` |
| [12](day_12/gemini_4_neon/xhigh/maintainable.py) | `xhigh` | 406 | 611 | 552 | 173.6809 | 17.5491 | 154.5591 | 9m 54s | 5 / 24 / 18 | `Side`, `DoorEdge`, `DoorOpenings`, `RoomSchematic`, `RoomGraph` |

</details>

<details>
<summary>Guarded Maintainability (high: Gemini 4 Neon, GPT-6.3 Astra, Claude Opus 5.6)</summary>

Each day links to its `maintainable_guarded.py`.

| Day | Model (`high`) | Init LOC | Ref LOC | Maint LOC | Guarded LOC | Init (ms) | Ref (ms) | Maint (ms) | Guarded (ms) | Guarded / Init | Classes / Funcs / `raise` | Classes Defined (`maintainable_guarded.py`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | --- |
| [01](day_01/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 46 | 75 | 91 | 73 | 0.2419 | 0.1739 | 0.2662 | 0.1704 | 0.70x | 0 / 5 / 1 | – |
| [01](day_01/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 22 | 43 | 28 | 28 | 0.1846 | 0.1834 | 0.2267 | 0.1680 | 0.91x | 0 / 3 / 0 | – |
| [01](day_01/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 23 | 29 | 35 | 31 | 0.1866 | 0.1835 | 0.2144 | 0.1685 | 0.90x | 0 / 3 / 0 | – |
| [02](day_02/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 68 | 72 | 111 | 114 | 0.0548 | 0.0110 | 0.0864 | 0.0240 | 0.44x | 0 / 5 / 1 | – |
| [02](day_02/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 30 | 38 | 38 | 37 | 0.0772 | 0.0210 | 0.0832 | 0.0581 | 0.75x | 0 / 2 / 0 | – |
| [02](day_02/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 31 | 36 | 58 | 39 | 0.1402 | 0.0574 | 0.2298 | 0.1235 | 0.88x | 0 / 3 / 0 | – |
| [03](day_03/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 85 | 167 | 128 | 147 | 43.4813 | 6.6662 | 47.1021 | 43.4191 | 1.00x | 1 / 7 / 0 | `_TreeGrid` |
| [03](day_03/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 60 | 72 | 73 | 70 | 13.1984 | 8.7141 | 13.2834 | 12.2127 | 0.93x | 0 / 3 / 0 | – |
| [03](day_03/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 61 | 83 | 66 | 76 | 38.8101 | 13.7388 | 76.9496 | 36.4646 | 0.94x | 0 / 4 / 0 | – |
| [04](day_04/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 67 | 146 | 110 | 100 | 17.8306 | 1.5133 | 19.3800 | 2.7314 | 0.15x | 0 / 7 / 0 | – |
| [04](day_04/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 38 | 47 | 36 | 38 | 5.6241 | 1.6003 | 11.1307 | 2.9354 | 0.52x | 0 / 4 / 0 | – |
| [04](day_04/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 35 | 43 | 51 | 45 | 4.9005 | 4.5800 | 4.1456 | 3.3377 | 0.68x | 0 / 4 / 0 | – |
| [05](day_05/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 124 | 251 | 236 | 177 | 5.5960 | 2.1670 | 12.5448 | 4.6369 | 0.83x | 0 / 15 / 2 | – |
| [05](day_05/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 53 | 65 | 74 | 63 | 8.5080 | 4.6458 | 6.0187 | 5.6408 | 0.66x | 0 / 4 / 0 | – |
| [05](day_05/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 77 | 93 | 95 | 85 | 8.6794 | 5.6500 | 8.5406 | 6.2321 | 0.72x | 0 / 5 / 0 | – |
| [06](day_06/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 270 | 306 | 355 | 268 | 11.0593 | 1.9623 | 3.6809 | 1.9834 | 0.18x | 1 / 7 / 11 | `GridTransform` |
| [06](day_06/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 76 | 75 | 95 | 83 | 3.1095 | 2.1251 | 2.8259 | 2.0394 | 0.66x | 0 / 6 / 1 | – |
| [06](day_06/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 117 | 119 | 122 | 121 | 5.3934 | 3.9865 | 5.2486 | 2.7558 | 0.51x | 0 / 6 / 1 | – |
| [07](day_07/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 251 | 342 | 334 | 274 | 8.8479 | 2.3433 | 10.5203 | 4.8422 | 0.55x | 2 / 11 / 7 | `_Constraint`, `_LinearRow` |
| [07](day_07/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 81 | 83 | 93 | 105 | 11.8284 | 2.4895 | 8.8892 | 7.0092 | 0.59x | 1 / 7 / 3 | `Expression` |
| [07](day_07/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 143 | 128 | 147 | 166 | 18.9010 | 4.3460 | 58.0503 | 7.8991 | 0.42x | 2 / 9 / 2 | `Rule`, `Equation` |
| [08](day_08/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 117 | 188 | 183 | 168 | 0.0186 | 0.0115 | 0.0264 | 0.0201 | 1.08x | 1 / 6 / 9 | `PasswordSpec` |
| [08](day_08/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 33 | 50 | 51 | 72 | 0.0178 | 0.0110 | 0.0203 | 0.0162 | 0.91x | 0 / 4 / 0 | – |
| [08](day_08/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 57 | 52 | 105 | 65 | 0.0191 | 0.0176 | 0.0254 | 0.0157 | 0.82x | 0 / 5 / 1 | – |
| [09](day_09/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 533 | 548 | 499 | 518 | 26.1694 | 13.7890 | 51.8433 | 18.2284 | 0.70x | 1 / 15 / 7 | `CircuitBoard` |
| [09](day_09/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 112 | 120 | 115 | 135 | 37.1369 | 22.6848 | 76.2799 | 24.3469 | 0.66x | 0 / 6 / 1 | – |
| [09](day_09/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 305 | 212 | 326 | 197 | 261.3716 | 50.4408 | 283.7196 | 93.4305 | 0.36x | 2 / 8 / 4 | `ContradictionError`, `Mainboard` |
| [10](day_10/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 456 | 754 | 515 | 513 | 228.4885 | 47.4356 | 299.5975 | 161.1420 | 0.71x | 2 / 14 / 9 | `_GridComponent`, `_RobotComponent` |
| [10](day_10/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 99 | 168 | 128 | 100 | 374.1523 | 84.6406 | 386.0287 | 297.1172 | 0.79x | 0 / 7 / 1 | – |
| [10](day_10/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 206 | 126 | 187 | 150 | 318.3524 | 216.2520 | 600.0732 | 270.5437 | 0.85x | 1 / 8 / 3 | `Region` |
| [11](day_11/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 233 | 244 | 355 | 310 | 25.5529 | 0.8232 | 97.4657 | 18.8428 | 0.74x | 2 / 14 / 3 | `Guard`, `Instruction` |
| [11](day_11/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 65 | 80 | 90 | 74 | 1.9594 | 0.9189 | 3.4613 | 1.4884 | 0.76x | 0 / 3 / 0 | – |
| [11](day_11/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 145 | 120 | 162 | 156 | 10.1467 | 1.3043 | 8.7826 | 5.6140 | 0.55x | 2 / 8 / 1 | `Segment`, `Instruction` |
| [12](day_12/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | 285 | 550 | 506 | 467 | 164.3706 | 11.5220 | 306.9005 | 154.8776 | 0.94x | 1 / 13 / 12 | `Room` |
| [12](day_12/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | 85 | 129 | 124 | 105 | 139.0720 | 66.4026 | 136.0769 | 109.7476 | 0.79x | 0 / 6 / 0 | – |
| [12](day_12/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | 174 | 215 | 229 | 208 | 129.9143 | 70.3918 | 502.1869 | 102.9059 | 0.79x | 1 / 10 / 0 | `Room` |

</details>
