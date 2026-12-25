# 2026 Cross-Model Starting-Code Swap Experiment

On the main 2026 leaderboard, each model refactors its own `initial.py`. That leaves a confound: does Gemini 4 Neon lead because it is the strongest refactorer, or because its own `initial.py` is a better starting point? This experiment separates the two by having Gemini 4 Neon, GPT-6.3 Astra, and Claude Opus 5.6 each refactor the other two models' `initial.py` scripts at `high` effort across all 12 days. See the [main README](../README.md) for the leaderboard and methodology, and the [ablation write-up](ABLATION.md) for the refactoring prompt study.

The three `high` `initial.py` baselines differ sharply in both speed and length before refactoring starts: GPT-6.3 Astra starts fastest and shortest (`4.10 ms` geomean, `594.87 ms` total, `754` lines), Gemini 4 Neon sits in the middle on speed with more than three times the code (`6.10 ms` geomean, `531.71 ms` total, `2,535` lines), and Claude Opus 5.6 starts slowest (`6.77 ms` geomean, `796.82 ms` total, `1,374` lines).

## Summary

- **Who refactors matters far more than what they start from** – across all 12 days, a two-way within-day ANOVA on log runtime attributes `50.7%` of variance to the refactorer and `19.2%` to the starting code (`30.1%` interaction and run-to-run noise); substituting the three-run repeat median on the diagonal removes Opus 5.6's slow first run and widens the split to `66.7%` refactorer against `14.5%` starting code
- **Gemini 4 Neon wins every starting codebase** – it leads on geomean runtime from its own `initial.py` (`1.24 ms`), Astra's (`1.31 ms`), and Opus 5.6's (`1.53 ms`), winning seven to nine of the 12 days in every column. Even Neon's slowest column (`1.53 ms`) beats both Astra's fastest (`1.86 ms`) and Opus 5.6's fastest (`1.62 ms`).
- **Claude Opus 5.6 beat Astra on both swapped codebases, with caveats** – it averaged `1.62 ms` on Astra's starting code and `1.84 ms` on Neon's (versus `1.86 ms` to `2.03 ms` for Astra), and none of its 24 swapped scripts was slower than its three-run self-refactor maximum. Its largest Day 12 gains rely on stricter assumptions about the puzzle input.
- **Starting code leaves a strong style fingerprint** – refactorer choice explains `84.1%` of log line-count variance against `11.6%` for starting code, yet every refactorer wrote its longest code on Neon's `2,535`-line baseline and its shortest on Astra's `754`-line baseline. Starting Neon from Astra's `initial.py` cut `1,043` lines (`28.6%` shorter) at nearly the same speed (`1.31 ms` vs `1.24 ms`).
- **Algorithmic anchoring still shows up on Day 09** – Day 09 is the one puzzle where starting code dominated (`67.8%` of variance), because both Neon and Astra carried over Opus 5.6's heavier all-tiles edge-decision propagation loop instead of switching to a lighter solver

## Setup

The swap grid pairs each of the three `high` models as refactorer against the other two models' `initial.py` scripts across all 12 days, giving `72` new runs (`6` off-diagonal pairs x `12` days) alongside the `36` existing self-refactors on the diagonal. Every swap script solved all verified parts with zero Ruff lint issues.

- **Blind staging** – each run used a fresh agent pointed at an opaque temporary directory (`case_<10hex>`) containing only `problem.txt`, `input.txt`, and `initial.py`, with the exact standard refactoring prompt and no mention of any model name or source
- **Isolation audit** – post-run inspection of all 72 child transcripts confirmed zero tool calls touching `2026/` or any `results.json`
- **Archiving and timing** – each script is archived verbatim as `day_<dd>/<refactorer>/high/refactored_from_<source>.py`, with metrics under `refactored_from_<source>` in that day's `results.json`. All 72 swap scripts were timed sequentially on an idle machine via `aoc.py record`.
- **Diagonal baselines** – the primary 3x3 matrix uses each model's original `refactored.py` on the diagonal to match the main leaderboard. Because Opus 5.6's original `refactored.py` was its slowest of three repeats on 11 of 12 days (`3.20 ms` vs `1.76 ms` and `2.06 ms`), key aggregates and variance splits are also reported with the per-day three-run repeat median (`refactored.py`, `refactored_2.py`, `refactored_3.py`) on the diagonal.

## Runtime Matrix and Variance Decomposition

Each cell reports the 12-day geometric mean runtime followed by the 12-day total runtime in parentheses. Diagonal cells also note the three-run repeat median in brackets. Marginals show the pooled 36-script geometric mean across each row or column (with the three-run repeat median diagonal in brackets).

| Refactorer \ Starting Code | Neon `initial.py` (`6.10 ms`) | Astra `initial.py` (`4.10 ms`) | Opus 5.6 `initial.py` (`6.77 ms`) | Row Geomean (36 Scripts) |
| --- | ---: | ---: | ---: | ---: |
| **Gemini 4 Neon** | **1.24 ms** (`88.42 ms`) [`1.34 ms`] | **1.31 ms** (`99.14 ms`) | **1.53 ms** (`92.37 ms`) | **1.36 ms** [`1.39 ms`] |
| **GPT-6.3 Astra** | 1.93 ms (`225.85 ms`) | 1.86 ms (`194.44 ms`) [`2.01 ms`] | 2.03 ms (`278.86 ms`) | 1.94 ms [`1.99 ms`] |
| **Claude Opus 5.6** | 1.84 ms (`195.49 ms`) | 1.62 ms (`184.11 ms`) | 3.20 ms (`370.95 ms`) [`2.13 ms`] | 2.12 ms [`1.85 ms`] |
| **Column Geomean (36 Scripts)** | 1.64 ms [`1.68 ms`] | 1.58 ms [`1.62 ms`] | 2.15 ms [`1.88 ms`] | |

- **Neon leads every column on both geomean and daily wins** – using the original diagonal, Neon won eight of 12 days on its own `initial.py` (beating Astra `10/12` and Opus 5.6 `10/12`), nine of 12 on Astra's (beating Astra `10/12` and Opus 5.6 `9/12`, while Astra won `0/12` on its own starting code), and seven of 12 on Opus 5.6's (beating Astra `7/12` and Opus 5.6 `11/12`). Using the three-run median diagonal gives nine, eight, and seven wins respectively, with Astra taking `1/12` on its own starting code.
- **Variance decomposition favours the refactorer over the starting code** – pooling the within-day sum of squares of `log(runtime)` across all 12 days splits `50.7%` refactorer, `19.2%` starting code, and `30.1%` interaction and noise with the original diagonal. Replacing the diagonal with three-run repeat medians drops the noise term and shifts the split to `66.7%` refactorer, `14.5%` starting code, and `18.8%` interaction and noise.
- **Opus 5.6's weak leaderboard score was partly a bad first draw, plus a small boost from cleaner starting code** – on swapped starting code, Opus 5.6 beat its original `refactored.py` on `23/24` runs, beat its three-run repeat median on `16/24` runs, and never exceeded its three-run self-refactor maximum (`0/24`). Starting from Astra's `initial.py` gave Opus 5.6 its fastest overall geomean (`1.62 ms`, beating Astra `7/12` days raw and `9/12` against Astra's three-run median).
- **Neon and Astra stayed balanced around their own repeat ranges** – across their 24 swapped runs, Neon fell below its three-run minimum on eight runs, within range on eight, and above its maximum on eight; Astra split almost identically (`8` below, `9` within, `7` above)

## Code Size and Style Transfer

All figures below are 12-day totals at `high` effort, using the same AST and token counts as the [ablation write-up](ABLATION.md). Wall times marked with `*` include API capacity errors or dropped and stalled connections and are not directly comparable across models.

| Role / Refactorer | Starting Code | Geomean | Total | Lines | Code Lines | Docstring Lines | Comments | Functions | Classes | `raise` | Refactor Time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `initial.py` baseline | Gemini 4 Neon | 6.10 ms | 531.71 ms | 2,535 | 1,545 | 677 (26.7%) | 24 | 68 | 2 | 38 | – |
| `initial.py` baseline | GPT-6.3 Astra | 4.10 ms | 594.87 ms | 754 | 510 | 69 (9.2%) | 29 | 48 | 0 | 6 | – |
| `initial.py` baseline | Claude Opus 5.6 | 6.77 ms | 796.82 ms | 1,374 | 871 | 269 (19.6%) | 41 | 64 | 3 | 11 | – |
| Gemini 4 Neon | Self | 1.24 ms | 88.42 ms | 3,643 | 2,303 | 851 (23.4%) | 46 | 102 | 14 | 64 | 137.0m |
| Gemini 4 Neon | GPT-6.3 Astra | 1.31 ms | 99.14 ms | 2,600 | 1,550 | 683 (26.3%) | 44 | 76 | 7 | 20 | 169.7m* |
| Gemini 4 Neon | Claude Opus 5.6 | 1.53 ms | 92.37 ms | 2,781 | 1,664 | 729 (26.2%) | 38 | 96 | 7 | 36 | 167.0m* |
| GPT-6.3 Astra | Gemini 4 Neon | 1.93 ms | 225.85 ms | 1,496 | 846 | 379 (25.3%) | 48 | 64 | 4 | 19 | 43.8m* |
| GPT-6.3 Astra | Self | 1.86 ms | 194.44 ms | 970 | 632 | 109 (11.2%) | 48 | 51 | 1 | 8 | 41.3m |
| GPT-6.3 Astra | Claude Opus 5.6 | 2.03 ms | 278.86 ms | 1,157 | 743 | 173 (15.0%) | 44 | 59 | 3 | 12 | 38.0m* |
| Claude Opus 5.6 | Gemini 4 Neon | 1.84 ms | 195.49 ms | 1,377 | 747 | 352 (25.6%) | 56 | 68 | 5 | 13 | 22.0m* |
| Claude Opus 5.6 | GPT-6.3 Astra | 1.62 ms | 184.11 ms | 1,007 | 595 | 182 (18.1%) | 53 | 53 | 0 | 9 | 20.8m* |
| Claude Opus 5.6 | Self | 3.20 ms | 370.95 ms | 1,256 | 718 | 285 (22.7%) | 51 | 64 | 6 | 9 | 21.9m |

- **Refactorer habits dominate code length, with a consistent source pull** – within-day ANOVA on `log(lines)` assigns `84.1%` of variance to the refactorer, `11.6%` to the starting code, and `4.3%` to interaction. Every single refactorer followed the exact length order of the input baselines: longest on Neon's `initial.py`, middle on Opus 5.6's, and shortest on Astra's.
- **Starting Neon from Astra's code removes over 1,000 lines with little speed loss** – Neon's total dropped from `3,643` lines (`2,303` executable, `14` classes, `64` `raise` statements) on its own code to `2,600` lines (`1,550` executable, `7` classes, `20` `raise` statements) on Astra's, while geomean runtime moved only from `1.24 ms` to `1.31 ms`.
- **Docstring density and class counts transfer from the starting script** – Astra's docstring share more than doubled from `11.2%` (`109` lines) on its own `initial.py` to `25.3%` (`379` lines) when refactoring Neon's `26.7%`-docstring baseline, and its total length grew `54.2%` (`970` to `1,496` lines). Conversely, Opus 5.6 wrote `0` classes across all 12 days when refactoring Astra's `0`-class `initial.py`, versus `5` on Neon's and `6` on its own.

## Findings on the Hard Days

Days 09 to 12 account for almost all of the total runtime and expose when a refactorer replaces an algorithm versus when it anchors on the existing design.

### Day 09: Source Anchoring Dominates

Starting code explained `67.8%` of within-day log-runtime variance (`66.7%` with three-run repeat medians) against `13.8%` (`12.5%`) for the refactorer. Opus 5.6's `261.37 ms` `initial.py` uses candidate shape sets in Part 1 and an undirected link-state dictionary with probing and recursive backtracking in Part 2. Although both Neon ([`27.24 ms`](day_09/gemini_4_neon/high/refactored_from_claude_opus_5_6.py), vs `11.28 ms` from Astra and `13.79 ms` self) and Astra ([`27.02 ms`](day_09/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py), vs `16.75 ms` from Neon and `22.68 ms` self) switched the storage to 4-bit direction masks, both carried over Opus 5.6's heavier all-tiles edge-decision propagation loop (with Neon also retaining probe-and-undo history tracking) instead of seeding only damaged tiles or propagating fixed shapes. That roughly doubled their Part 1 runtime (`12.72 ms` and `12.47 ms` against `4.17 ms` to `8.51 ms` from the other two starting scripts).

### Day 10: Refactorer Dominates

Refactorer choice explained `87.2%` of log-runtime variance (`95.7%` with three-run repeat medians) against `4.0%` (`1.1%`) for starting code. Regardless of whether the starting script already had pairwise reverse-BFS tables (Neon's `initial.py`) or used single-robot heuristics (Astra's and Opus 5.6's `initial.py`), Neon combined exact two-robot pattern databases with shortest-common-supersequence lower bounds inside bucketed A*, finishing in `47.44 ms` (self), `45.12 ms` (from Astra), and [`34.74 ms`](day_10/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) (from Opus). Astra used two-robot reverse-BFS tables on its own code (`84.64 ms`) and Neon's (`132.50 ms`) and stayed on single-robot bucketed A* on Opus 5.6's (`173.40 ms`), while Opus 5.6 stayed on single-robot bucketed A* across all three starting points (`137.36 ms` to `216.25 ms`); neither Astra nor Opus 5.6 added shortest-common-supersequence bounds.

### Day 11: Shared Convergence, Execution Gap Remains

All nine refactors converged on piecewise-constant step-function delta tracking, reducing Neon's `25.55 ms` and Opus 5.6's `10.15 ms` starting scripts to `0.62 ms` to `1.61 ms`. Within that band, refactorer choice still explained `71.4%` of variance (`65.8%` with three-run medians) and starting code `24.7%` (`30.5%`): Neon stayed roughly twice as fast in every column (`0.62 ms` to `0.82 ms` vs `0.92 ms` to `1.61 ms` for Astra and `1.12 ms` to `1.52 ms` for Opus 5.6), while every refactorer recorded its fastest Day 11 script when starting from Astra's compact `1.96 ms` `initial.py`.

### Day 12: Generality Versus Speed

Refactorer choice explained `50.4%` of variance (`79.3%` with three-run medians), with `42.0%` (`15.6%`) interaction driven by Opus 5.6's swing from `70.39 ms` on its own code to `9.88 ms` (from Neon) and `10.98 ms` (from Astra). Neon compiled reusable pruned room topologies and reached [`8.30 ms`](day_12/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) from Opus, `11.52 ms` self, and `27.50 ms` from Astra while passing the puzzle's worked example (`19472200`). Opus 5.6's fast swapped scripts traded generality for speed: [`refactored_from_gemini_4_neon.py`](day_12/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) (`9.88 ms`) passes the worked example but assumes rooms are acyclic mazes, and [`refactored_from_gpt_6_3_astra.py`](day_12/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) (`10.98 ms`) assumes recursive and mundane grids connect identical sides, raising `ValueError` on the worked example. Astra kept full Dijkstra expansion across all three starting points (`52.32 ms` to `66.40 ms`), passing the worked example in every case.

## Caveats

- **Swap wall times are not directly comparable** – `36` of the `72` swap runs lost wall time to API capacity errors or dropped and stalled connections (`24/24` for Neon, `8/24` for Astra, `4/24` for Opus 5.6; recorded under `notes` in each day's `results.json`). Execution runtimes were unaffected because every script was timed sequentially on an idle machine afterwards.
- **Generality assumptions in Opus 5.6's swapped scripts** – both Day 10 swap scripts ([`from Neon`](day_10/claude_opus_5_6/high/refactored_from_gemini_4_neon.py), [`from Astra`](day_10/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py)) assume in Part 1 that every robot occupies its own walled-off maze with its own shelter; on Day 12, [`from Neon`](day_12/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) assumes acyclic room mazes and [`from Astra`](day_12/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) raises `ValueError` on the worked example
- **Static checks on verbatim archives** – all `72/72` swap scripts pass `ruff check` with zero issues. Under default 88-character `ruff format --check`, `67/72` pass while five Opus 5.6 swap scripts formatted at 79-character width would reformat (Days 02, 07, 09, and 11 from Neon, and Day 08 from Astra). Under `pyrefly check`, `71/72` pass with zero errors; [`day_10/gemini_4_neon/high/refactored_from_claude_opus_5_6.py`](day_10/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) triggers 10 `[unbound-name]` static false positives on lines 453–460 for variables conditionally initialised under `if use_scs:`.
- **Day 12 Neon from Opus stress test** – the agent turn for [`day_12/gemini_4_neon/high/refactored_from_claude_opus_5_6.py`](day_12/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) ended while an extra randomised stress-test script was still running, after `refactored.py` had already been written, checked, and verified on both the puzzle input and the worked example

## Per-Day Results

Each cell shows total runtime in milliseconds (Part 1 + Part 2 median) and line count in parentheses, linking to the archived script. The fastest refactored script on each day for a given starting codebase is bolded.

<details>
<summary>Starting from Gemini 4 Neon <code>initial.py</code></summary>

| Day | Initial | Gemini 4 Neon | GPT-6.3 Astra | Claude Opus 5.6 |
| --- | ---: | ---: | ---: | ---: |
| 01 | [0.2419 ms (46)](day_01/gemini_4_neon/high/initial.py) | [0.1739 ms (75)](day_01/gemini_4_neon/high/refactored.py) | [0.1845 ms (43)](day_01/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [**0.1707 ms (26)**](day_01/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 02 | [0.0548 ms (68)](day_02/gemini_4_neon/high/initial.py) | [**0.0110 ms (72)**](day_02/gemini_4_neon/high/refactored.py) | [0.0214 ms (38)](day_02/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [0.0113 ms (66)](day_02/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 03 | [43.4813 ms (85)](day_03/gemini_4_neon/high/initial.py) | [**6.6662 ms (167)**](day_03/gemini_4_neon/high/refactored.py) | [12.2881 ms (74)](day_03/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [12.7109 ms (83)](day_03/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 04 | [17.8306 ms (67)](day_04/gemini_4_neon/high/initial.py) | [**1.5133 ms (146)**](day_04/gemini_4_neon/high/refactored.py) | [2.6450 ms (54)](day_04/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [3.4819 ms (69)](day_04/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 05 | [5.5960 ms (124)](day_05/gemini_4_neon/high/initial.py) | [**2.1670 ms (251)**](day_05/gemini_4_neon/high/refactored.py) | [3.6963 ms (97)](day_05/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [4.3818 ms (107)](day_05/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 06 | [11.0593 ms (270)](day_06/gemini_4_neon/high/initial.py) | [**1.9623 ms (306)**](day_06/gemini_4_neon/high/refactored.py) | [2.2817 ms (149)](day_06/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [2.1487 ms (107)](day_06/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 07 | [8.8479 ms (251)](day_07/gemini_4_neon/high/initial.py) | [2.3433 ms (342)](day_07/gemini_4_neon/high/refactored.py) | [**1.5412 ms (145)**](day_07/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [3.0921 ms (136)](day_07/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 08 | [0.0186 ms (117)](day_08/gemini_4_neon/high/initial.py) | [0.0115 ms (188)](day_08/gemini_4_neon/high/refactored.py) | [**0.0087 ms (92)**](day_08/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [0.0163 ms (67)](day_08/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 09 | [26.1694 ms (533)](day_09/gemini_4_neon/high/initial.py) | [**13.7890 ms (548)**](day_09/gemini_4_neon/high/refactored.py) | [16.7516 ms (210)](day_09/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [17.4739 ms (234)](day_09/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 10 | [228.4885 ms (456)](day_10/gemini_4_neon/high/initial.py) | [**47.4356 ms (754)**](day_10/gemini_4_neon/high/refactored.py) | [132.5027 ms (265)](day_10/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [140.5958 ms (134)](day_10/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 11 | [25.5529 ms (233)](day_11/gemini_4_neon/high/initial.py) | [**0.8232 ms (244)**](day_11/gemini_4_neon/high/refactored.py) | [1.6117 ms (156)](day_11/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [1.5231 ms (164)](day_11/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |
| 12 | [164.3706 ms (285)](day_12/gemini_4_neon/high/initial.py) | [11.5220 ms (550)](day_12/gemini_4_neon/high/refactored.py) | [52.3185 ms (173)](day_12/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | [**9.8848 ms (184)**](day_12/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) |

</details>

<details>
<summary>Starting from GPT-6.3 Astra <code>initial.py</code></summary>

| Day | Initial | Gemini 4 Neon | GPT-6.3 Astra | Claude Opus 5.6 |
| --- | ---: | ---: | ---: | ---: |
| 01 | [0.1846 ms (22)](day_01/gpt_6_3_astra/high/initial.py) | [0.1901 ms (71)](day_01/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [0.1834 ms (43)](day_01/gpt_6_3_astra/high/refactored.py) | [**0.1693 ms (26)**](day_01/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 02 | [0.0772 ms (30)](day_02/gpt_6_3_astra/high/initial.py) | [0.0245 ms (66)](day_02/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [0.0210 ms (38)](day_02/gpt_6_3_astra/high/refactored.py) | [**0.0111 ms (42)**](day_02/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 03 | [13.1984 ms (60)](day_03/gpt_6_3_astra/high/initial.py) | [**7.0952 ms (105)**](day_03/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [8.7141 ms (72)](day_03/gpt_6_3_astra/high/refactored.py) | [8.9102 ms (76)](day_03/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 04 | [5.6241 ms (38)](day_04/gpt_6_3_astra/high/initial.py) | [**1.5573 ms (71)**](day_04/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [1.6003 ms (47)](day_04/gpt_6_3_astra/high/refactored.py) | [3.0031 ms (44)](day_04/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 05 | [8.5080 ms (53)](day_05/gpt_6_3_astra/high/initial.py) | [**2.7279 ms (214)**](day_05/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [4.6458 ms (65)](day_05/gpt_6_3_astra/high/refactored.py) | [3.8730 ms (79)](day_05/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 06 | [3.1095 ms (76)](day_06/gpt_6_3_astra/high/initial.py) | [**1.4070 ms (236)**](day_06/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [2.1251 ms (75)](day_06/gpt_6_3_astra/high/refactored.py) | [2.0483 ms (91)](day_06/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 07 | [11.8284 ms (81)](day_07/gpt_6_3_astra/high/initial.py) | [**1.6106 ms (213)**](day_07/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [2.4895 ms (83)](day_07/gpt_6_3_astra/high/refactored.py) | [2.0047 ms (110)](day_07/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 08 | [0.0178 ms (33)](day_08/gpt_6_3_astra/high/initial.py) | [**0.0096 ms (110)**](day_08/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [0.0110 ms (50)](day_08/gpt_6_3_astra/high/refactored.py) | [0.0162 ms (45)](day_08/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 09 | [37.1369 ms (112)](day_09/gpt_6_3_astra/high/initial.py) | [**11.2767 ms (330)**](day_09/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [22.6848 ms (120)](day_09/gpt_6_3_astra/high/refactored.py) | [14.6080 ms (142)](day_09/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 10 | [374.1523 ms (99)](day_10/gpt_6_3_astra/high/initial.py) | [**45.1177 ms (496)**](day_10/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [84.6406 ms (168)](day_10/gpt_6_3_astra/high/refactored.py) | [137.3574 ms (108)](day_10/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 11 | [1.9594 ms (65)](day_11/gpt_6_3_astra/high/initial.py) | [**0.6194 ms (193)**](day_11/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [0.9189 ms (80)](day_11/gpt_6_3_astra/high/refactored.py) | [1.1249 ms (90)](day_11/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |
| 12 | [139.0720 ms (85)](day_12/gpt_6_3_astra/high/initial.py) | [27.5011 ms (495)](day_12/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | [66.4026 ms (129)](day_12/gpt_6_3_astra/high/refactored.py) | [**10.9808 ms (154)**](day_12/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) |

</details>

<details>
<summary>Starting from Claude Opus 5.6 <code>initial.py</code></summary>

| Day | Initial | Gemini 4 Neon | GPT-6.3 Astra | Claude Opus 5.6 |
| --- | ---: | ---: | ---: | ---: |
| 01 | [0.1866 ms (23)](day_01/claude_opus_5_6/high/initial.py) | [0.1752 ms (72)](day_01/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [**0.1721 ms (34)**](day_01/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [0.1835 ms (29)](day_01/claude_opus_5_6/high/refactored.py) |
| 02 | [0.1402 ms (31)](day_02/claude_opus_5_6/high/initial.py) | [0.0203 ms (85)](day_02/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [**0.0201 ms (38)**](day_02/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [0.0574 ms (36)](day_02/claude_opus_5_6/high/refactored.py) |
| 03 | [38.8101 ms (61)](day_03/claude_opus_5_6/high/initial.py) | [**10.6040 ms (85)**](day_03/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [12.1929 ms (70)](day_03/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [13.7388 ms (83)](day_03/claude_opus_5_6/high/refactored.py) |
| 04 | [4.9005 ms (35)](day_04/claude_opus_5_6/high/initial.py) | [**1.9035 ms (103)**](day_04/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [1.9727 ms (47)](day_04/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [4.5800 ms (43)](day_04/claude_opus_5_6/high/refactored.py) |
| 05 | [8.6794 ms (77)](day_05/claude_opus_5_6/high/initial.py) | [**4.3737 ms (164)**](day_05/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [4.4481 ms (72)](day_05/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [5.6500 ms (93)](day_05/claude_opus_5_6/high/refactored.py) |
| 06 | [5.3934 ms (117)](day_06/claude_opus_5_6/high/initial.py) | [**1.6132 ms (236)**](day_06/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [2.1112 ms (106)](day_06/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [3.9865 ms (119)](day_06/claude_opus_5_6/high/refactored.py) |
| 07 | [18.9010 ms (143)](day_07/claude_opus_5_6/high/initial.py) | [2.6212 ms (255)](day_07/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [**1.9956 ms (95)**](day_07/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [4.3460 ms (128)](day_07/claude_opus_5_6/high/refactored.py) |
| 08 | [0.0191 ms (57)](day_08/claude_opus_5_6/high/initial.py) | [0.0206 ms (169)](day_08/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [**0.0086 ms (67)**](day_08/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [0.0176 ms (52)](day_08/claude_opus_5_6/high/refactored.py) |
| 09 | [261.3716 ms (305)](day_09/claude_opus_5_6/high/initial.py) | [27.2376 ms (330)](day_09/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [**27.0211 ms (175)**](day_09/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [50.4408 ms (212)](day_09/claude_opus_5_6/high/refactored.py) |
| 10 | [318.3524 ms (206)](day_10/claude_opus_5_6/high/initial.py) | [**34.7443 ms (601)**](day_10/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [173.4040 ms (166)](day_10/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [216.2520 ms (126)](day_10/claude_opus_5_6/high/refactored.py) |
| 11 | [10.1467 ms (145)](day_11/claude_opus_5_6/high/initial.py) | [**0.7576 ms (230)**](day_11/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [1.4684 ms (115)](day_11/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [1.3043 ms (120)](day_11/claude_opus_5_6/high/refactored.py) |
| 12 | [129.9143 ms (174)](day_12/claude_opus_5_6/high/initial.py) | [**8.2992 ms (451)**](day_12/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | [54.0493 ms (172)](day_12/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | [70.3918 ms (215)](day_12/claude_opus_5_6/high/refactored.py) |

</details>
