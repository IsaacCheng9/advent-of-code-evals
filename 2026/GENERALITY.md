# 2026 Generality Audit

Every archived solution in this repository solves the official `input.txt` on the first try. Passing a single puzzle input, however, leaves hidden input-assumption overfitting invisible: a script that assumes every Day 10 robot lives in its own walled-off maze, drops backtracking on Day 09, or hard-codes centre doors on Day 12 still scores 23/23 on the leaderboard.

This audit evaluates all `564` archived Python scripts across all `12` days of Advent of Code 2026 (`4` models, `3` effort levels, and `7` benchmark phases) against `519` deterministic test cases (`121` Tier 1 baselines and `398` Tier 2 specification stress tests), totalling `24,393` evaluations, with each script in its own subprocess and a fresh module reload per case, at a `5.0 s` per-case timeout. See the [main README](../README.md) for the leaderboard, [ABLATION.md](ABLATION.md) for the refactoring prompt study, and [SWAP.md](SWAP.md) for the cross-model starting-code swap experiment.

## Summary

- **Overall generality is high on evaluations (`98.24%`) but reveals clear cracks at the script level (`84.6%`)** – `477` of `564` scripts passed every test case (`23,964` of `24,393` evaluations), with five of the 12 days achieving a clean `47/47` sweep (Days 01, 02, 04, 05, and 11).
- **Tier 1 baselines passed `99.98%` (`5,686/5,687`), with one worked-example crash** – the sole Tier 1 failure in the archive is [`day_12/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py`](day_12/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py), which raises `ValueError: Recursive and mundane rooms join different sides` on the verbatim worked example from `problem.txt`.
- **Gemini 4 Neon leads on script all-pass rate, GPT-6.3 Astra leads on evaluation pass rate, and Claude Opus 5.6 trails at `high` due to refactoring regressions** – across core `initial` and `refactored` runs (`72` scripts per model), Neon leads (`64/72`, `88.9%`) ahead of Opus 5.6 (`61/72`), Astra (`57/72`; `61/72` excluding Day 03 blank lines), and Opus 5.5 (`54/72`); across all seven `high`-effort phases (`96` scripts per model), Neon leads (`88/96`, `91.7%`), Astra posts the highest evaluation pass rate (`99.06%`, `86/96` scripts), and Opus 5.6 drops to `77/96` (`80.2%`).
- **More refactors fixed prior failures than introduced new ones at the script level, but net failing evaluations rose because of Claude Opus 5.6** – across all `420` paired non-initial scripts, `32` fixed prior failures while `23` introduced new ones, yet refactors added `115` failing case evaluations while removing `97` (raising failing evaluations from `291` to `309`); Opus 5.6 alone caused `14` of the `23` script regressions (`60.9%`, `37` case failures fixed vs `80` introduced), against `2/132` (`1.5%`) for Neon and `1/108` (`0.9%`) for Astra.
- **Speed did not require sacrificing generality on the hard days** – on Days 10 and 12 the fastest high-effort script in the archive also passed 100% of cases (`34.74 ms` `44/44` on Day 10 and `8.30 ms` `20/20` on Day 12), and on Day 09 the fastest self-refactored high-effort script (`13.79 ms` `46/46`, plus `11.74 ms` `46/46` at `xhigh`) beat every failing self-refactor, trailing only Neon's `11.28 ms` swap of Astra's no-backtracking baseline.

## Methodology and Test Suite Design

Each day's audit suite in `scripts/generality/days/` pairs an independent reference oracle with deterministic test cases organised into two tiers:

- **Tier 1 (`121` cases, `5,687` evaluations)** – verbatim worked examples from `problem.txt` plus synthetic baselines matching the structural shape and invariants of `input.txt`.
- **Tier 2 (`398` cases, `18,706` evaluations)** – specification-compliant edge cases and algorithmic stress tests probing assumptions that happen to hold on `input.txt` (such as coupled Part 1 equations on Day 07, large indices on Day 08, backtracking-required loops on Day 09, shared-component robots and extra shelters on Day 10, extreme constant and interval scales on Day 11, and off-centre doors, even room sizes, and cyclic mazes on Day 12).

Every reference oracle is validated up front against `2026/day_*/input.txt` and `verified_answers` in `results.json` (`uv run python -m scripts.generality validate`). During an audit run (`uv run python -m scripts.generality run --timeout 5.0 --workers 2` on `main` at `90f6521`), `scripts/generality/worker.py` isolates each script in a dedicated subprocess, loads a fresh module per test case so caches start cold, suppresses stdout, and enforces a `5.0 s` `SIGALRM` timer backed by a hard process kill fallback. Outcomes are categorised as `pass`, `wrong_answer` (`W`), `exception` (`E`), or `timeout` (`T`).

### Per-Day Audit Overview

Each day covers `47` archived scripts: `12` `initial.py`, `12` `refactored.py`, `6` repeat refactors (`refactored_2.py`, `refactored_3.py` at `high`), `6` cross-model swaps (`refactored_from_*.py` at `high`), `8` unguarded `maintainable.py`, and `3` guarded `maintainable_guarded.py` at `high`.

| Day | Puzzle | Cases (Total / T1 / T2) | Scripts All-Pass | Failed Evals (W / E / T) | Primary Failure Mode |
| --- | --- | :---: | ---: | :---: | --- |
| 01 | Dusty Shed | 30 (8 / 22) | 47/47 | 0 (0 / 0 / 0) | – |
| 02 | Fulminating Farmland | 82 (16 / 66) | 47/47 | 0 (0 / 0 / 0) | – |
| 03 | Foggy Forest | 44 (22 / 22) | 43/47 | 4 (0 / 4 / 0) | Trailing blank lines in Part 1 (`int('', 2)`) |
| 04 | Perilous Pier | 32 (8 / 24) | 47/47 | 0 (0 / 0 / 0) | – |
| 05 | Rhythmic Factory | 58 (8 / 50) | 47/47 | 0 (0 / 0 / 0) | – |
| 06 | Obscured Airfield | 31 (6 / 25) | 44/47 | 6 (0 / 6 / 0) | Duplicate undirected edges breaking `len(adj) == 2` |
| 07 | Lava Flows | 25 (5 / 20) | 40/47 | 27 (3 / 23 / 1) | Acyclic Part 1 shortcut failing on coupled systems |
| 08 | Word Pass | 58 (10 / 48) | 41/47 | 28 (0 / 3 / 25) | Forward Part 1 simulation timing out on huge starts |
| 09 | Peaceful Parlor | 46 (12 / 34) | 34/47 | 52 (0 / 52 / 0) | Deduction-only Part 2 solver without backtracking |
| 10 | Icy Expanse | 44 (14 / 30) | 28/47 | 93 (32 / 61 / 0) | Isolated-robot Part 1 assumption and `S == R` checks |
| 11 | Sprawling Warehouse | 49 (8 / 41) | 47/47 | 0 (0 / 0 / 0) | – |
| 12 | Unfathomable Workshop | 20 (4 / 16) | 12/47 | 219 (22 / 195 / 2) | Centre-door, equal-grid-size, and acyclic-maze assumptions |
| **Total** | | **519 (121 / 398)** | **477/564** | **429 (57 / 344 / 28)** | |

### Consensus Disagreement, Edge-Spec Categories, and Sensitivity Analysis

To prevent ambiguous test cases from distorting headline conclusions, the runner flags any case where a majority of the `12` `initial.py` scripts fail. Across all `519` cases, exactly one case triggered an initial-consensus disagreement, and two additional Tier 2 categories sit on the boundary of input framing rather than core puzzle algorithms:

- **Initial-consensus disagreement – Day 12 `t2_mismatched_door_offsets`** – `8` of `12` `initial.py` scripts failed (`4` returned `9765624`, `1` returned `inf`, and `3` raised exceptions), while `4` of `12` `initial.py` scripts and `17` of `47` scripts overall matched the exact oracle answer (`13671878`). In this test, two adjacent rooms have openings on touching walls at different row or column offsets, so stepping across the wall hits `#` instead of entering the neighbouring doorway; scripts that collapse each side to a single abstract port without checking offset alignment silently teleport between mismatched doors (`9765624`), whereas scripts that track actual boundary coordinates route cleanly around the blocked interface.
- **Input framing – Day 03 `trailing_blank_lines`** – `t2_trailing_blank_lines_p1` appends blank lines at the end of the grid and hits `4` GPT-6.3 Astra scripts that call `int(..., 2)` (via `str.translate` or `str.replace`) over unfiltered `text.splitlines()` without stripping blank lines (Part 2 stripped or ignored them, so `0/47` failed `t2_trailing_blank_lines_p2`).
- **Inferred edge format – Day 06 `duplicate_undirected_edges`** – `t2_duplicate_edges_15x15_p1` and `t2_p2_duplicate_edges_41x41` list the same undirected wire in both directions, inferred from the puzzle statement that `1-2` means the same thing as `2-1`. That hits `3` Claude Opus 5.5 `refactored.py` scripts that switched adjacency from sets to lists and identified grid corners via `len(adj) == 2`.

Removing those four framing/edge-format cases (two on Day 03, two on Day 06) or also removing Day 12's `t2_mismatched_door_offsets` shifts the overall script pass rate by at most two percentage points and leaves every major conclusion intact:

| Case Set | Cases | Scripts All-Pass | Eval Pass Rate | W / E / T |
| --- | ---: | ---: | ---: | :---: |
| All cases | 519 | 477/564 (84.6%) | 23,964/24,393 (98.24%) | 57 / 344 / 28 |
| Excluding Day 03 + Day 06 edge-spec cases | 515 | 484/564 (85.8%) | 23,786/24,205 (98.27%) | 57 / 334 / 28 |
| Also excluding Day 12 `mismatched_door_offsets` | 514 | 488/564 (86.5%) | 23,769/24,158 (98.39%) | 43 / 318 / 28 |

## Apples-to-Apples Model Comparisons

Raw 564-script totals are not directly comparable across models because phase coverage differs: Gemini 4 Neon and Claude Opus 5.6 have `168` scripts each (`151/168` = `89.9%` and `139/168` = `82.7%`), GPT-6.3 Astra has `144` (`123/144` = `85.4%`, having run `maintainable.py` only at `high`), and Claude Opus 5.5 has `84` (`64/84` = `76.2%`, with no repeats, swaps, or guarded maintainability). The three tables below compare models only on matched slices.

### Table A: Core `initial` vs `refactored` (All 4 Models x 3 Efforts)

Every model contributes `36` `initial.py` and `36` `refactored.py` scripts (`72` combined). 'Strict Core' excludes the four Day 03 `trailing_blank_lines` and Day 06 `duplicate_undirected_edges` cases.

| Model | Phase | All Cases | Strict Core (Excl. D03/D06) | Eval Pass Rate | W / E / T |
| --- | --- | ---: | ---: | ---: | :---: |
| **Gemini 4 Neon** | `initial` | 32/36 (88.9%) | 32/36 (88.9%) | 1,534/1,557 (98.52%) | 3 / 20 / 0 |
| **Gemini 4 Neon** | `refactored` | 32/36 (88.9%) | 32/36 (88.9%) | 1,534/1,557 (98.52%) | 3 / 20 / 0 |
| **Gemini 4 Neon** | **Combined (72)** | **64/72 (88.9%)** | **64/72 (88.9%)** | **3,068/3,114 (98.52%)** | **6 / 40 / 0** |
| **Claude Opus 5.6** | `initial` | 30/36 (83.3%) | 30/36 (83.3%) | 1,530/1,557 (98.27%) | 2 / 20 / 5 |
| **Claude Opus 5.6** | `refactored` | 31/36 (86.1%) | 31/36 (86.1%) | 1,526/1,557 (98.01%) | 6 / 25 / 0 |
| **Claude Opus 5.6** | **Combined (72)** | **61/72 (84.7%)** | **61/72 (84.7%)** | **3,056/3,114 (98.14%)** | **8 / 45 / 5** |
| **GPT-6.3 Astra** | `initial` | 28/36 (77.8%) | 31/36 (86.1%) | 1,530/1,557 (98.27%) | 5 / 22 / 0 |
| **GPT-6.3 Astra** | `refactored` | 29/36 (80.6%) | 30/36 (83.3%) | 1,527/1,557 (98.07%) | 10 / 20 / 0 |
| **GPT-6.3 Astra** | **Combined (72)** | **57/72 (79.2%)** | **61/72 (84.7%)** | **3,057/3,114 (98.17%)** | **15 / 42 / 0** |
| **Claude Opus 5.5** | `initial` | 26/36 (72.2%) | 26/36 (72.2%) | 1,514/1,557 (97.24%) | 9 / 17 / 17 |
| **Claude Opus 5.5** | `refactored` | 28/36 (77.8%) | 31/36 (86.1%) | 1,516/1,557 (97.37%) | 1 / 39 / 1 |
| **Claude Opus 5.5** | **Combined (72)** | **54/72 (75.0%)** | **57/72 (79.2%)** | **3,030/3,114 (97.30%)** | **10 / 56 / 18** |

- **Neon led both raw and strict core benchmarks with zero timeouts** – its `8` core failures across `72` scripts were confined entirely to Day 12 (`6` scripts) and Day 10 `medium` (`2` scripts).
- **Astra's apparent core dip is largely Day 03 blank lines** – excluding Day 03 trailing blank lines moves Astra from `57/72` (`79.2%`) up to `61/72` (`84.7%`), tying Opus 5.6 on script pass rate and edging it slightly on evaluation pass rate (`98.17%` vs `98.14%`).
- **Opus 5.5 trailed every rival on both phases on all cases** – its `initial.py` scripts accumulated `17` of the `28` timeouts in the archive (`15` on Day 08, `1` on Day 07, and `1` on Day 12), and all three of its `refactored.py` scripts regressed on Day 06's duplicate edges (under Strict Core `refactored`, Opus 5.5 ties Opus 5.6 at `31/36` and edges Astra's `30/36`).

### Table B: Full 7-Phase Comparison at `high` Effort

Gemini 4 Neon, GPT-6.3 Astra, and Claude Opus 5.6 share an identical `96`-script high-effort benchmark (`12` `initial`, `12` `refactored`, `12` `refactored_2`, `12` `refactored_3`, `24` `swap`, `12` `maintainable`, `12` `maintainable_guarded`). Claude Opus 5.5 ran three of the seven phases (`initial`, `refactored`, and `maintainable`; `36` scripts total) and is listed below for reference.

| Model (`high`) | `initial` | `refactored` | `ref_2` | `ref_3` | `swap` (24) | `maint` | `guarded` | Total All-Pass | Strict (Excl. D03/D06) | Eval Pass Rate | W / E / T |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | ---: | ---: | ---: | :---: |
| **Gemini 4 Neon** | 11/12 | 11/12 | 11/12 | 10/12 | 23/24 | 11/12 | 11/12 | **88/96 (91.7%)** | **88/96 (91.7%)** | 4,096/4,152 (98.65%) | 3 / 53 / 0 |
| **GPT-6.3 Astra** | 10/12 | 10/12 | 11/12 | 11/12 | 22/24 | 11/12 | 11/12 | 86/96 (89.6%) | 87/96 (90.6%) | **4,113/4,152 (99.06%)** | 6 / 33 / 0 |
| **Claude Opus 5.6** | 10/12 | 10/12 | 10/12 | 9/12 | 19/24 | 10/12 | 9/12 | 77/96 (80.2%) | 77/96 (80.2%) | 4,049/4,152 (97.52%) | 18 / 85 / 0 |
| Claude Opus 5.5* | 9/12 | 9/12 | – | – | – | 10/12 | – | 28/36 (77.8%) | 29/36 (80.6%) | 1,526/1,557 (98.01%) | 3 / 16 / 12 |

*Opus 5.5 did not run repeat, swap, or guarded maintainability phases (`36` high-effort scripts vs `96` for the other three models).

At `high` effort, Neon and Astra separate cleanly from Opus 5.6. Neon wins script all-pass rate (`88/96` vs `86/96`, or `88/96` vs `87/96` excluding Day 03), whereas Astra posts the highest evaluation pass rate (`99.06%`, `39` total failed evaluations against Neon's `56` and Opus 5.6's `103`) because Astra solved Day 12 completely on every self-authored high-effort phase (`6/6` at `20/20`) while failing only `4` cases each on Day 09, whereas Neon's self-authored Day 12 scripts failed `6` to `10` cases each.

### Table C: Effort Scaling (`medium` vs `high` vs `xhigh`)

Pooled script pass rates rose with effort across both `initial` (`35/48` to `40/48` to `41/48`) and `refactored` (`38/48` to `40/48` to `42/48`) and `wrong_answer` counts dropped to zero at `xhigh`, though the trend was not uniform across every model or metric: Opus 5.6 `refactored.py` worsened with effort (`11/12` -> `10/12` -> `10/12`, rising from `1` to `8` to `22` failed evaluations), and pooled `initial.py` evaluation pass rate dipped slightly from `98.46%` at `high` to `98.41%` at `xhigh`:

| Effort | Phase | All 4 Models (48) | Eval Pass Rate | W / E / T | Neon (12) | Astra (12) | Opus 5.6 (12) | Opus 5.5 (12) |
| --- | --- | ---: | ---: | :---: | :---: | :---: | :---: | :---: |
| `medium` | `initial` | 35/48 (72.9%) | 2,021/2,076 (97.35%) | 16 / 28 / 11 | 10/12 | 8/12 | 9/12 | 8/12 |
| `medium` | `refactored` | 38/48 (79.2%) | 2,030/2,076 (97.78%) | 8 / 38 / 0 | 10/12 | 8/12 | 11/12 | 9/12 |
| `high` | `initial` | 40/48 (83.3%) | 2,044/2,076 (98.46%) | 3 / 23 / 6 | 11/12 | 10/12 | 10/12 | 9/12 |
| `high` | `refactored` | 40/48 (83.3%) | 2,036/2,076 (98.07%) | 12 / 27 / 1 | 11/12 | 10/12 | 10/12 | 9/12 |
| `xhigh` | `initial` | 41/48 (85.4%) | 2,043/2,076 (98.41%) | 0 / 28 / 5 | 11/12 | 10/12 | 11/12 | 9/12 |
| `xhigh` | `refactored` | 42/48 (87.5%) | 2,037/2,076 (98.12%) | 0 / 39 / 0 | 11/12 | 11/12 | 10/12 | 10/12 |

The largest jump occurs between `medium` and `high` (`+5` passing `initial.py` scripts), where Neon stops assuming one shelter per component on Day 10, Astra stops assuming centre doors on Day 12 and isolated robots on Day 10, Opus 5.6 switches Day 08 Part 1 from simulation to backward inversion, and Claude Opus 5.5 fixes Day 10's `extra_shelters`. Moving from `high` to `xhigh` adds modest gains on `initial.py` (`40/48` to `41/48`) and `refactored.py` (`40/48` to `42/48`), though Opus 5.6 `xhigh/refactored.py` drops from its `xhigh/initial.py` baseline of `11/12` to `10/12` and increases its failed evaluations from `10` to `22` after introducing new assumptions on Days 10 and 12.

## Does Refactoring Hurt or Help Generality?

To measure refactoring's causal effect without baseline confounds, every one of the `420` non-initial scripts was paired directly against the exact `initial.py` it started from (its own `initial.py` for self-refactors, repeats, and ablations; `source_model`'s `high/initial.py` for cross-model swaps). Outcomes partition cleanly into seven mutually exclusive transitions:

- `both_pass` (`336`) – both scripts pass all cases.
- `fail_to_pass` (`25`) – the refactor fixes every failure in `initial.py`.
- `fail_better` (`5`) – the refactor fixes a strict subset of failures without introducing any new ones.
- `fail_same` (`31`) – both scripts fail the exact same set of test cases.
- `pass_to_fail` (`16`) – `initial.py` passed 100% of cases and the refactor broke at least one.
- `fail_worse` (`5`) – the refactor kept every failure in `initial.py` and added new ones.
- `fail_mixed` (`2`) – the refactor fixed some prior failures while introducing new ones. Both mixed scripts ended with strictly more failures than they started with: [`day_10/claude_opus_5_5/xhigh/refactored.py`](day_10/claude_opus_5_5/xhigh/refactored.py) fixed `2` `extra_shelters` cases while breaking `4` shared-component Part 1 cases (`3 -> 5` failures), and [`day_12/claude_opus_5_6/high/refactored_from_gemini_4_neon.py`](day_12/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) fixed `3` mismatched-grid-size cases while breaking `4` off-centre and cyclic-maze cases (`9 -> 10` failures).

Counting `fail_mixed` in both directional totals gives `32` scripts that fixed prior failures (`25 + 5 + 2`) and `23` that introduced new failures (`16 + 5 + 2`). At the individual case-evaluation level, however, those `420` paired scripts removed `97` prior case failures while introducing `115` new ones, raising total failing evaluations from `291` to `309` (`+18` net) – driven entirely by Claude Opus 5.6 (`37` fixed vs `80` introduced, `+43` net), whereas Astra (`-8`), Neon (`-10`), and Opus 5.5 (`-7`) all reduced failing evaluations overall.

### Paired Transitions by Phase

| Phase | Scripts | `both_pass` | `fail_to_pass` | `fail_better` | `fail_same` | `pass_to_fail` | `fail_worse` | `fail_mixed` | Fixed Prior | Introduced Failures | Cases (Fixed / Intro) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| `refactored` | 144 | 109 | 11 | 0 | 14 | 7 | 2 | 1 | 12 (8.3%) | 10 (6.9%) | 43 / 48 |
| `refactored_2` | 36 | 30 | 2 | 0 | 2 | 1 | 1 | 0 | 2 (5.6%) | 2 (5.6%) | 5 / 11 |
| `refactored_3` | 36 | 29 | 1 | 1 | 2 | 2 | 1 | 0 | 2 (5.6%) | 3 (8.3%) | 4 / 15 |
| `swap` | 72 | 59 | 5 | 1 | 3 | 3 | 0 | 1 | 7 (9.7%) | 4 (5.6%) | 19 / 25 |
| `maintainable` | 96 | 79 | 5 | 3 | 7 | 2 | 0 | 0 | 8 (8.3%) | 2 (2.1%) | 25 / 10 |
| `maintainable_guarded` | 36 | 30 | 1 | 0 | 3 | 1 | 1 | 0 | 1 (2.8%) | 2 (5.6%) | 1 / 6 |
| **Total** | **420** | **336** | **25** | **5** | **31** | **16** | **5** | **2** | **32 (7.6%)** | **23 (5.5%)** | **97 / 115** |

### Paired Transitions by Model

| Model | Scripts | `both_pass` | `fail_to_pass` | `fail_better` | `fail_same` | `pass_to_fail` | `fail_worse` | `fail_mixed` | Fixed Prior | Introduced Failures | Cases (Fixed / Intro) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **GPT-6.3 Astra** | 108 | 88 | 7 | 1 | 11 | 1 | 0 | 0 | 8 (7.4%) | **1 (0.9%)** | 13 / 5 |
| **Gemini 4 Neon** | 132 | 116 | 3 | 2 | 9 | 1 | 1 | 0 | 5 (3.8%) | **2 (1.5%)** | 14 / 4 |
| **Claude Opus 5.6** | 132 | 101 | 8 | 1 | 8 | 10 | 3 | 1 | 10 (7.6%) | **14 (10.6%)** | 37 / 80 |
| **Claude Opus 5.5** | 48 | 31 | 7 | 1 | 3 | 4 | 1 | 1 | 9 (18.8%) | **6 (12.5%)** | 33 / 26 |
| **Total** | **420** | **336** | **25** | **5** | **31** | **16** | **5** | **2** | **32 (7.6%)** | **23 (5.5%)** | **97 / 115** |

The asymmetry across model families is stark:

- **Claude Opus 5.6 accounts for `14` of the `23` script regressions (`60.9%`) and `80` of the `115` introduced case failures (`69.6%`)** – `8` of its `14` regressions came from narrowing Day 10 Part 1 to isolated robots (`refactored` at `high`/`xhigh`, `refactored_3`, both swaps, `maintainable` at `high`/`xhigh`, and `maintainable_guarded`), `5` came from introducing centre-door or acyclic-maze assumptions on Day 12 (`refactored_2`, `refactored_3`, both swaps, and `xhigh/refactored`), and `1` came from dropping Day 09 backtracking in [`refactored_2.py`](day_09/claude_opus_5_6/high/refactored_2.py).
- **GPT-6.3 Astra regressed only once in `108` refactors (`0.9%`)** – its sole regression was [`day_10/gpt_6_3_astra/high/refactored.py`](day_10/gpt_6_3_astra/high/refactored.py), which switched Part 1 to independent per-robot shortest paths; meanwhile, Astra fixed `7` prior failures completely (mostly Day 03 trailing blank lines plus Opus 5.6's Day 07 Part 1 bug in the swap).
- **Gemini 4 Neon regressed twice in `132` refactors (`1.5%`) and `0/36` times in standard `refactored.py`** – its only two regressions were a defensive `len(seed) < 2` check added in [`day_08/gemini_4_neon/high/refactored_3.py`](day_08/gemini_4_neon/high/refactored_3.py) (`pass_to_fail`) and a stricter centre-door check in [`day_12/gemini_4_neon/high/maintainable_guarded.py`](day_12/gemini_4_neon/high/maintainable_guarded.py) (`fail_worse`, `9 -> 10` failures).
- **Claude Opus 5.5 showed both the highest fix rate (`18.8%`) and the highest regression rate (`12.5%`)** – its seven complete fixes came from unifying Day 07's Part 1 and Part 2 solvers and replacing Day 08's forward simulation with backward `isqrt` inversion (plus two partial fixes on Day 10 `xhigh/refactored.py` and Day 12 `high/maintainable.py`), while its `6` regressions were `3` Day 06 duplicate-edge breaks and `3` Day 10 isolated-robot restrictions.

### Cross-Model Swap Matrix at `high` Effort

Each cell reports scripts passing all cases (`X/12`) followed by total failed evaluations (`W` / `E` / `T`, with `0` timeouts across all cells) and failing days in parentheses. The diagonal uses each model's original `high/refactored.py`.

| Refactorer \ Starting Code | Neon `initial.py` (`11/12`, 9 fails) | Astra `initial.py` (`10/12`, 5 fails) | Opus 5.6 `initial.py` (`10/12`, 7 fails) | Row Total (36) |
| --- | :---: | :---: | :---: | ---: |
| **Gemini 4 Neon** | 11/12 (9 fails: D12) | 11/12 (4 fails: D09) | **12/12 (0 fails)** | **34/36 (13 fails)** |
| **GPT-6.3 Astra** | 11/12 (6 fails: D12) | 10/12 (9 fails: D09, D10) | 11/12 (3 fails: D12) | 32/36 (18 fails) |
| **Claude Opus 5.6** | 10/12 (15 fails: D10, D12) | 9/12 (20 fails: D09, D10, D12) | 10/12 (8 fails: D10, D12) | 29/36 (43 fails) |

- **Neon refactoring Opus 5.6 achieved a perfect `12/12` (`0` failures across `519` cases)** – it fixed both of Opus 5.6's `initial.py` bugs (Day 07's acyclic Part 1 shortcut and Day 12's mismatched recursive/mundane grid sizes) while producing the fastest Day 10 (`34.74 ms`) and Day 12 (`8.30 ms`) scripts in the archive.
- **Neon never broke a starting codebase, yet inherited Astra's missing Day 09 backtracking** – when starting from Astra's `initial.py`, Neon fixed Day 03's trailing blank lines and kept Day 12 at `20/20`, leaving only Astra's Day 09 deduction-only solver.
- **Opus 5.6 refactoring Astra was the worst cell in the matrix (`9/12`, `20` failed evaluations)** – it inherited Day 09's missing backtracking (`4` fails), narrowed Day 10 Part 1 to independent per-robot paths (`5` fails), and rewrote Astra's `20/20` Day 12 Dijkstra solver into a `9/20` script that crashed on the Tier 1 worked example (`11` fails).

### Prompt Ablation at `high` Effort

Comparing all six non-swap high-effort phases across the three shared models (`36` scripts per phase):

| Phase (`high`, 3 Models) | Scripts All-Pass | Failed Evals (W / E / T) | Neon (12) | Astra (12) | Opus 5.6 (12) |
| --- | ---: | :---: | :---: | :---: | :---: |
| `initial` | 31/36 (86.1%) | 21 (2 / 19 / 0) | 11/12 (9) | 10/12 (5) | 10/12 (7) |
| `maintainable` | **32/36 (88.9%)** | **18 (0 / 18 / 0)** | 11/12 (6) | 11/12 (4) | 10/12 (8) |
| `refactored_2` | **32/36 (88.9%)** | 27 (1 / 26 / 0) | 11/12 (9) | 11/12 (4) | 10/12 (14) |
| `refactored` | 31/36 (86.1%) | 26 (11 / 15 / 0) | 11/12 (9) | 10/12 (9) | 10/12 (8) |
| `maintainable_guarded` | 31/36 (86.1%) | 26 (1 / 25 / 0) | 11/12 (10) | 11/12 (4) | 9/12 (12) |
| `refactored_3` | 30/36 (83.3%) | 32 (1 / 31 / 0) | 10/12 (9) | 11/12 (4) | 9/12 (19) |

Unguarded `maintainable.py` was the most generality-preserving phase in the benchmark (`32/36` scripts, `18` failed evaluations, and `0` wrong answers, beating even `initial.py`). Guarded `maintainable_guarded.py` (`31/36`, `26` failures) accounts for its `+8` gap in two places: `+4` from Opus 5.6 retaining its Day 07 Part 1 acyclic shortcut (instead of unifying with Part 2 as it did in `maintainable.py`, while still adding an isolated-robot check on Day 10 in both phases), and `+4` from Neon on Day 12 (`+3` retained `mismatched_rec_and_mundane_sizes` failures that `maintainable.py` had fixed, `14/20` vs `11/20` in `initial.py`, plus `+1` new `t2_off_center_mundane_only` failure from an explicit mundane centre-door check, leaving `10/20`). Performance-focused `refactored_3.py` fared worst (`30/36`, `32` failed evaluations), combining Neon's Day 08 `len(seed) < 2` rejection with Opus 5.6's Day 07, Day 10, and Day 12 failures.

## Speed vs Generality on the Hard Days

A tempting conclusion from [SWAP.md](SWAP.md) and the repeat variance findings is that aggressive speedups inherently trade away generality. The audit largely undercuts that hypothesis: on Days 10 and 12 the fastest general scripts matched or beat every failing script in the archive, while on Day 09 the fastest general `high` script (`13.79 ms`, `46/46`, and `11.74 ms`, `46/46` at `xhigh`) beat every failing self-refactor and trailed only Neon's deduction-only swap from Astra (`11.28 ms`, `42/46`). Runtimes below are `total_runtime_ms` (Part 1 + Part 2 median) from `2026/day_*/results.json`.

| Day | Fastest 100%-Passing (`high`) | Runtime | LOC | Cases | Fastest Failing (`high`) | Runtime | LOC | Cases | Overfit Assumption |
| --- | --- | ---: | ---: | :---: | --- | ---: | ---: | :---: | --- |
| **09** | [Neon `refactored.py`](day_09/gemini_4_neon/high/refactored.py) | `13.79 ms` | 548 | 46/46 | [Neon `from Astra`](day_09/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | `11.28 ms` | 330 | 42/46 | Inherited Astra's no-backtracking solver |
| 09 | [Neon `refactored_2.py`](day_09/gemini_4_neon/high/refactored_2.py) | `15.65 ms` | 530 | 46/46 | [Opus 5.6 `from Astra`](day_09/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) | `14.61 ms` | 142 | 42/46 | Inherited Astra's no-backtracking solver |
| 09 | [Astra `from Neon`](day_09/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | `16.75 ms` | 210 | 46/46 | [Opus 5.6 `refactored_2.py`](day_09/claude_opus_5_6/high/refactored_2.py) | `15.99 ms` | 154 | 42/46 | Dropped backtracking fallback |
| **10** | [Neon `from Opus 5.6`](day_10/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | **`34.74 ms`** | 601 | 44/44 | [Astra `refactored.py`](day_10/gpt_6_3_astra/high/refactored.py) | `84.64 ms` | 168 | 39/44 | Independent per-robot Part 1 paths |
| 10 | [Neon `refactored_3.py`](day_10/gemini_4_neon/high/refactored_3.py) | `41.53 ms` | 723 | 44/44 | [Opus 5.6 `refactored_3.py`](day_10/claude_opus_5_6/high/refactored_3.py) | `109.80 ms` | 206 | 39/44 | Rejected shared-component robots |
| **12** | [Neon `from Opus 5.6`](day_12/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) | **`8.30 ms`** | 451 | 20/20 | [Opus 5.6 `refactored_2.py`](day_12/claude_opus_5_6/high/refactored_2.py) | `9.03 ms` | 163 | 10/20 | Middle-door + equal-grid assumptions |
| 12 | [Neon `from Astra`](day_12/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | `27.50 ms` | 495 | 20/20 | [Opus 5.6 `from Neon`](day_12/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) | `9.88 ms` | 184 | 10/20 | Middle-door + acyclic-maze assumptions |
| 12 | [Astra `refactored.py`](day_12/gpt_6_3_astra/high/refactored.py) | `66.40 ms` | 129 | 20/20 | [Opus 5.6 `from Astra`](day_12/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) | `10.98 ms` | 154 | 9/20 | Same-sides + acyclic + middle doors |

- **Day 09** – Neon's `13.79 ms` `high/refactored.py` (`46/46`, and `11.74 ms` `46/46` at `xhigh`) kept full backtracking and still beat every failing self-refactor, including Opus 5.6 `refactored_2.py` (`15.99 ms`, `42/46`) and Astra `refactored_2.py` (`19.59 ms`, `42/46`). The only faster high-effort script (`11.28 ms`) was Neon refactoring Astra's already non-backtracking `initial.py`.
- **Day 10** – the top five `high`-effort scripts (all Neon, `34.74 ms` to `47.79 ms`) passed `44/44`, `1.8x` to `2.4x` as fast as the fastest failing `high` script (`84.64 ms`).
- **Day 12** – Neon's [`8.30 ms` `refactored_from_claude_opus_5_6.py`](day_12/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) passed `20/20` and beat every failing Day 12 script in the archive, the fastest of which took `9.03 ms`, proving that reusable pruned room topologies did not require hard-coding middle doors or acyclic rooms.

## Failure Taxonomy by Day

### Day 03: Foggy Forest (`43/47`, `4` exceptions)

Four GPT-6.3 Astra scripts ([`medium/initial.py`](day_03/gpt_6_3_astra/medium/initial.py), [`medium/refactored.py`](day_03/gpt_6_3_astra/medium/refactored.py), [`high/initial.py`](day_03/gpt_6_3_astra/high/initial.py), and [`xhigh/initial.py`](day_03/gpt_6_3_astra/xhigh/initial.py)) parse Part 1 with `int(..., 2)` (via `str.translate` or `str.replace`) over unfiltered `text.splitlines()`, raising `ValueError: invalid literal for int() with base 2: ''` on `t2_trailing_blank_lines_p1`. All `47` scripts pass every algorithmic and geometric case on both parts.

### Day 06: Obscured Airfield (`44/47`, `6` exceptions)

All three Claude Opus 5.5 `refactored.py` scripts ([`medium`](day_06/claude_opus_5_5/medium/refactored.py), [`high`](day_06/claude_opus_5_5/high/refactored.py), and [`xhigh`](day_06/claude_opus_5_5/xhigh/refactored.py)) replaced adjacency `set`s from `initial.py` with `list`s while finding grid corners via `len(adj) == 2`. When an undirected edge is listed from both endpoints (`t2_duplicate_edges_15x15_p1` and `t2_p2_duplicate_edges_41x41`), every corner gets degree `4` instead of `2`, leaving the corner list empty and triggering `ValueError` or `IndexError`. All `44` other scripts deduplicate edges and pass `31/31`.

### Day 07: Lava Flows (`40/47`, `3` wrong answers, `23` exceptions, `1` timeout)

In the official `input.txt`, Part 1's dependency graph happens to be acyclic with integer midpoints, whereas Part 2 introduces coupled cycles requiring linear algebra. Seven Claude scripts – Opus 5.5 `initial.py` at all three efforts, Opus 5.6 `initial.py` at `medium` and `high`, plus Opus 5.6 `high` [`refactored_3.py`](day_07/claude_opus_5_6/high/refactored_3.py) and [`maintainable_guarded.py`](day_07/claude_opus_5_6/high/maintainable_guarded.py) – kept a separate Part 1 solver instead of calling their general Gaussian-elimination solver (an iterative substitution loop in five scripts, and a stack-based dependency resolver in Opus 5.5 `medium` and `xhigh` `initial.py`). That breaks on three failure modes:

- **Coupled Part 1 equations** (`t2_coupled_p1_small`, `t2_coupled_p1_medium`, `t2_rational_thirds_coupled_p1`) – iterative substitution stalls without resolving `SHOVEL` (`KeyError` or `ValueError`), while Opus 5.5 `medium` and `xhigh` `initial.py`'s stack-based dependency resolvers raise `KeyError` on unresolved cycle intermediates.
- **Half-integer intermediate midpoints** (`t2_half_int_acyclic_p1`) – [`day_07/claude_opus_5_6/high/initial.py`](day_07/claude_opus_5_6/high/initial.py) (`locate`), along with [`refactored_3.py`](day_07/claude_opus_5_6/high/refactored_3.py) (`follow`) and [`maintainable_guarded.py`](day_07/claude_opus_5_6/high/maintainable_guarded.py) (`follow_rules`), kept integer floor division `// len(sources)` (performing `// 2` on midpoints), returning `108,209` instead of `109,210`; [`medium/initial.py`](day_07/claude_opus_5_6/medium/initial.py) explicitly rejects odd sums with `ValueError: Fractional midpoint`.
- **Redundant Part 1 equations** (`t2_redundant_p1`) – [`day_07/claude_opus_5_5/medium/initial.py`](day_07/claude_opus_5_5/medium/initial.py) enters an infinite loop and times out, while [`xhigh/initial.py`](day_07/claude_opus_5_5/xhigh/initial.py) raises `ValueError: Cycle detected at SHOVEL`.

Every Neon and Astra script, and every Opus 5.5/5.6 refactor that unified Part 1 onto Part 2's exact rational linear solver, passed `25/25`.

### Day 08: Word Pass (`41/47`, `3` exceptions, `25` timeouts)

Five Claude scripts – Opus 5.5 `initial.py` across all three efforts, Opus 5.5 `high` [`maintainable.py`](day_08/claude_opus_5_5/high/maintainable.py), and Opus 5.6 [`medium/initial.py`](day_08/claude_opus_5_6/medium/initial.py) – solve Part 2 in `O(log log p)` time by inverting blocks backwards with `isqrt`, yet leave Part 1 simulating the string forward (`while len(s) < end`). That single architectural shortcut causes all `5` timeouts per script (`25` of the `28` timeouts in the entire audit) on the four `huge_start` cases (`10**18`, `2**64`, `10**30`, and the float-`sqrt` trap) plus `t2_deep_chain_len2_11hops_p1`, and the runaway list growth causes multi-gigabyte memory growth before the `5.0 s` alarm fires.

The one non-timeout failure on Day 08 is [`day_08/gemini_4_neon/high/refactored_3.py`](day_08/gemini_4_neon/high/refactored_3.py), which added a defensive `ValueError: Seed must contain at least 2 characters` guard and rejected the three single-character seed cases (`extreme_seed_length`).

### Day 09: Peaceful Parlor (`34/47`, `52` exceptions)

All `13` failing scripts fail the exact same four `backtracking_required_p2` puzzles (`6x6`, `8x8`, `10x10`, `12x12`), where local constraint propagation stalls and a valid single-loop solution requires search/backtracking. That set comprises every single GPT-6.3 Astra script across all efforts and self-phases (`10/10`), both high-effort swaps that inherited Astra's deduction-only `initial.py` ([Neon from Astra](day_09/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) and [Opus 5.6 from Astra](day_09/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py)), and [`day_09/claude_opus_5_6/high/refactored_2.py`](day_09/claude_opus_5_6/high/refactored_2.py), which dropped its own `initial.py`'s backtracking fallback during refactoring. Every Neon and Opus 5.5 self-script, and every other Opus 5.6 script, passed `46/46`.

### Day 10: Icy Expanse (`28/47`, `32` wrong answers, `61` exceptions)

In the official `input.txt`, every robot occupies its own walled-off connected component containing exactly one shelter. Two Part 1 and Part 2 generalisations exposed `19` failing scripts:

- **Shared-component Part 1 robots (`shared_component_matching_p1` and `shared_component_blocking_p1`)** – when multiple robots share a connected component and move one step at a time, anonymous-robot matching equivalence holds: whenever two robots' paths cross or meet, swapping their identities eliminates collisions at zero extra cost, so the exact minimum non-colliding move count equals the minimum-weight bipartite matching between robots and distinct shelters rather than incurring physical blocking overhead. Six scripts (Astra `medium` `initial`/`refactored`, Astra `high` [`refactored.py`](day_10/gpt_6_3_astra/high/refactored.py), and Opus 5.6 `high` [`refactored.py`](day_10/claude_opus_5_6/high/refactored.py) plus both of Opus 5.6's swaps) summed independent per-robot nearest-shelter distances instead of assigning distinct shelters (`30` wrong answers). Eight more scripts (Opus 5.5 `medium`/`high`/`xhigh` `refactored.py`, plus Opus 5.6 `high` `refactored_3`/`maintainable`/`maintainable_guarded` and `xhigh` `refactored`/`maintainable`) explicitly raised `ValueError` when two robots could reach each other (`40` exceptions), and [`day_10/claude_opus_5_5/xhigh/initial.py`](day_10/claude_opus_5_5/xhigh/initial.py) raised `Unequal robots and shelters in an area` on `2r3s`.
- **Extra shelters (`extra_shelters`, `S > R`)** – `8` scripts rejected or mishandled components with more shelters than robots: Neon's three `medium` scripts (`initial`, `refactored`, `maintainable`) raised `ValueError` in Part 2 (`6` exceptions), Opus 5.5 `medium/initial.py` locked each robot to its nearest Part 1 shelter and returned wrong Part 2 answers (`13` vs `7`, `132` vs `28`), Opus 5.5 `xhigh/initial.py` rejected `S != R` in Part 1, and Opus 5.5 `medium`/`high` `refactored.py` plus Opus 5.6 `xhigh/refactored.py` rejected `S != R` in both parts.

Notice that all `11` of Gemini 4 Neon's `high` and `xhigh` scripts passed `44/44`.

### Day 12: Unfathomable Workshop (`12/47`, `22` wrong answers, `195` exceptions, `2` timeouts)

Day 12 accounts for `51.0%` of all failed evaluations (`219/429`). Only `12` scripts passed `20/20`: `8` GPT-6.3 Astra scripts (all `6` self-phases at `high` plus `initial`/`refactored` at `xhigh`), `2` Gemini 4 Neon swaps ([`from Opus 5.6`](day_12/gemini_4_neon/high/refactored_from_claude_opus_5_6.py) and [`from Astra`](day_12/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py)), and `2` Claude Opus 5.5 `xhigh` scripts (`initial`/`refactored`). Zero Claude Opus 5.6 scripts passed all `20` cases. Four assumptions drove nearly all failures:

- **Centre-door and odd-size assumptions (`off_center_aligned_doors`, `door_wall_asymmetry`, `varied_room_sizes`, `non_center_root_crossing`)** – `24` scripts assumed every boundary doorway sits in the exact middle cell of an odd-sized wall, including all `12` of Neon's self-authored scripts, Astra `medium`, Astra `from Neon`, Opus 5.5 `medium`, and Opus 5.6 `high` repeats/swaps and `xhigh`.
- **Equal recursive and mundane grid sizes (`mismatched_rec_and_mundane_sizes`)** – `15` of the `17` failing scripts split the combined non-blank room lines in half (`size = len(rows) // 2`; `rows[:size], rows[size:]`), scrambling both grids whenever the two grids differ in size (for example, `3x3` recursive with `5x5` mundane); only the `2` Opus 5.5 `high` scripts ([`initial.py`](day_12/claude_opus_5_5/high/initial.py) and [`refactored.py`](day_12/claude_opus_5_5/high/refactored.py)) slice `lines[:n]` and `lines[n : 2 * n]` using the recursive grid's width `n`, which passes `t2_rec_5_mundane_3`, raises an exception on `t2_rec_1_mundane_5`, and truncates the mundane grid into a timeout on `t2_rec_3_mundane_5`. Across the three cases, that produced `15` to `17` exceptions per case (`47` total) plus the `2` timeouts across Opus 5.6 `high` (all `6` self-runs), Opus 5.6 `xhigh` (`initial`, `refactored`), Astra's swap from Opus 5.6, Opus 5.5 `medium`/`high`, and Neon `high` self-runs (`initial`, `refactored`, `refactored_2`, `maintainable_guarded`).
- **Abstract side-only door matching (`mismatched_door_offsets`)** – `30` scripts failed (`14` wrong answers, `16` exceptions), either rejecting non-centre doors up front, connecting opposite sides regardless of door coordinate alignment, or detecting the misaligned doors and rejecting the input instead of routing around them (five Neon scripts).
- **Acyclic-maze and identical-side shortcuts** – three Opus 5.6 scripts ([`high/refactored_from_gemini_4_neon.py`](day_12/claude_opus_5_6/high/refactored_from_gemini_4_neon.py), [`high/refactored_from_gpt_6_3_astra.py`](day_12/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py), and [`xhigh/refactored.py`](day_12/claude_opus_5_6/xhigh/refactored.py)) assumed every room maze is a tree and raised `ValueError` whenever a room contained a loop or multiple routes (hitting `cyclic_mazes_and_multiple_routes`, `detour_via_north_south`, and `case_sensitive_and_symbol_names` because those cases include rooms with cycles). [`refactored_from_gpt_6_3_astra.py`](day_12/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) went one step further and asserted that recursive and mundane grids always join the same sides, crashing on `t1_worked_example`.

### Five Clean Days (`47/47`)

Days 01 (`Dusty Shed`, `30` cases), 02 (`Fulminating Farmland`, `82` cases), 04 (`Perilous Pier`, `32` cases), 05 (`Rhythmic Factory`, `58` cases), and 11 (`Sprawling Warehouse`, `49` cases) achieved `47/47` with zero failures across `11,797` evaluations. Day 11 is particularly notable: all `47` scripts – from compact `64`-line baselines to `0.42 ms` step-function refactors – handled negative location IDs, zero-solution gaps, `2**45`-ID interval merging (`t2_deep_merging_doubling`), `10**20` constants beyond signed 64-bit integer bounds, `32,769`-interval fragmentation, and a `35`-fold (`2**35` forward-piece) cascade without a single wrong answer, exception, or timeout.

## Complete Failing-Script Appendix

All `87` scripts with at least one failed evaluation are listed below, grouped by day. Days 01, 02, 04, 05, and 11 had `0` failing scripts.

<details>
<summary>Day 03: Foggy Forest (4 failing scripts)</summary>

| Script | Model | Effort | Phase | Passed | W / E / T | Failing Categories |
| --- | --- | --- | --- | ---: | :---: | --- |
| [`day_03/gpt_6_3_astra/medium/initial.py`](day_03/gpt_6_3_astra/medium/initial.py) | GPT-6.3 Astra | `medium` | `initial` | 43/44 | 0 / 1 / 0 | `trailing_blank_lines` |
| [`day_03/gpt_6_3_astra/medium/refactored.py`](day_03/gpt_6_3_astra/medium/refactored.py) | GPT-6.3 Astra | `medium` | `refactored` | 43/44 | 0 / 1 / 0 | `trailing_blank_lines` |
| [`day_03/gpt_6_3_astra/high/initial.py`](day_03/gpt_6_3_astra/high/initial.py) | GPT-6.3 Astra | `high` | `initial` | 43/44 | 0 / 1 / 0 | `trailing_blank_lines` |
| [`day_03/gpt_6_3_astra/xhigh/initial.py`](day_03/gpt_6_3_astra/xhigh/initial.py) | GPT-6.3 Astra | `xhigh` | `initial` | 43/44 | 0 / 1 / 0 | `trailing_blank_lines` |

</details>

<details>
<summary>Day 06: Obscured Airfield (3 failing scripts)</summary>

| Script | Model | Effort | Phase | Passed | W / E / T | Failing Categories |
| --- | --- | --- | --- | ---: | :---: | --- |
| [`day_06/claude_opus_5_5/medium/refactored.py`](day_06/claude_opus_5_5/medium/refactored.py) | Claude Opus 5.5 | `medium` | `refactored` | 29/31 | 0 / 2 / 0 | `duplicate_undirected_edges` |
| [`day_06/claude_opus_5_5/high/refactored.py`](day_06/claude_opus_5_5/high/refactored.py) | Claude Opus 5.5 | `high` | `refactored` | 29/31 | 0 / 2 / 0 | `duplicate_undirected_edges` |
| [`day_06/claude_opus_5_5/xhigh/refactored.py`](day_06/claude_opus_5_5/xhigh/refactored.py) | Claude Opus 5.5 | `xhigh` | `refactored` | 29/31 | 0 / 2 / 0 | `duplicate_undirected_edges` |

</details>

<details>
<summary>Day 07: Lava Flows (7 failing scripts)</summary>

| Script | Model | Effort | Phase | Passed | W / E / T | Failing Categories |
| --- | --- | --- | --- | ---: | :---: | --- |
| [`day_07/claude_opus_5_6/medium/initial.py`](day_07/claude_opus_5_6/medium/initial.py) | Claude Opus 5.6 | `medium` | `initial` | 21/25 | 0 / 4 / 0 | `coupled_part1`, `rational_intermediates` |
| [`day_07/claude_opus_5_6/high/initial.py`](day_07/claude_opus_5_6/high/initial.py) | Claude Opus 5.6 | `high` | `initial` | 21/25 | 1 / 3 / 0 | `coupled_part1`, `rational_intermediates` |
| [`day_07/claude_opus_5_6/high/refactored_3.py`](day_07/claude_opus_5_6/high/refactored_3.py) | Claude Opus 5.6 | `high` | `refactored_3` | 21/25 | 1 / 3 / 0 | `coupled_part1`, `rational_intermediates` |
| [`day_07/claude_opus_5_6/high/maintainable_guarded.py`](day_07/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | `high` | `maintainable_guarded` | 21/25 | 1 / 3 / 0 | `coupled_part1`, `rational_intermediates` |
| [`day_07/claude_opus_5_5/medium/initial.py`](day_07/claude_opus_5_5/medium/initial.py) | Claude Opus 5.5 | `medium` | `initial` | 21/25 | 0 / 3 / 1 | `coupled_part1`, `rational_intermediates`, `redundant_equations` |
| [`day_07/claude_opus_5_5/high/initial.py`](day_07/claude_opus_5_5/high/initial.py) | Claude Opus 5.5 | `high` | `initial` | 22/25 | 0 / 3 / 0 | `coupled_part1`, `rational_intermediates` |
| [`day_07/claude_opus_5_5/xhigh/initial.py`](day_07/claude_opus_5_5/xhigh/initial.py) | Claude Opus 5.5 | `xhigh` | `initial` | 21/25 | 0 / 4 / 0 | `coupled_part1`, `rational_intermediates`, `redundant_equations` |

</details>

<details>
<summary>Day 08: Word Pass (6 failing scripts)</summary>

| Script | Model | Effort | Phase | Passed | W / E / T | Failing Categories |
| --- | --- | --- | --- | ---: | :---: | --- |
| [`day_08/gemini_4_neon/high/refactored_3.py`](day_08/gemini_4_neon/high/refactored_3.py) | Gemini 4 Neon | `high` | `refactored_3` | 55/58 | 0 / 3 / 0 | `extreme_seed_length` |
| [`day_08/claude_opus_5_6/medium/initial.py`](day_08/claude_opus_5_6/medium/initial.py) | Claude Opus 5.6 | `medium` | `initial` | 53/58 | 0 / 0 / 5 | `deep_reversal_chain`, `huge_start` |
| [`day_08/claude_opus_5_5/medium/initial.py`](day_08/claude_opus_5_5/medium/initial.py) | Claude Opus 5.5 | `medium` | `initial` | 53/58 | 0 / 0 / 5 | `deep_reversal_chain`, `huge_start` |
| [`day_08/claude_opus_5_5/high/initial.py`](day_08/claude_opus_5_5/high/initial.py) | Claude Opus 5.5 | `high` | `initial` | 53/58 | 0 / 0 / 5 | `deep_reversal_chain`, `huge_start` |
| [`day_08/claude_opus_5_5/high/maintainable.py`](day_08/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | `high` | `maintainable` | 53/58 | 0 / 0 / 5 | `deep_reversal_chain`, `huge_start` |
| [`day_08/claude_opus_5_5/xhigh/initial.py`](day_08/claude_opus_5_5/xhigh/initial.py) | Claude Opus 5.5 | `xhigh` | `initial` | 53/58 | 0 / 0 / 5 | `deep_reversal_chain`, `huge_start` |

</details>

<details>
<summary>Day 09: Peaceful Parlor (13 failing scripts)</summary>

| Script | Model | Effort | Phase | Passed | W / E / T | Failing Categories |
| --- | --- | --- | --- | ---: | :---: | --- |
| [`day_09/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py`](day_09/gemini_4_neon/high/refactored_from_gpt_6_3_astra.py) | Gemini 4 Neon | `high` | `refactored_from_gpt_6_3_astra` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/gpt_6_3_astra/medium/initial.py`](day_09/gpt_6_3_astra/medium/initial.py) | GPT-6.3 Astra | `medium` | `initial` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/gpt_6_3_astra/medium/refactored.py`](day_09/gpt_6_3_astra/medium/refactored.py) | GPT-6.3 Astra | `medium` | `refactored` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/gpt_6_3_astra/high/initial.py`](day_09/gpt_6_3_astra/high/initial.py) | GPT-6.3 Astra | `high` | `initial` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/gpt_6_3_astra/high/refactored.py`](day_09/gpt_6_3_astra/high/refactored.py) | GPT-6.3 Astra | `high` | `refactored` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/gpt_6_3_astra/high/refactored_2.py`](day_09/gpt_6_3_astra/high/refactored_2.py) | GPT-6.3 Astra | `high` | `refactored_2` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/gpt_6_3_astra/high/refactored_3.py`](day_09/gpt_6_3_astra/high/refactored_3.py) | GPT-6.3 Astra | `high` | `refactored_3` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/gpt_6_3_astra/high/maintainable.py`](day_09/gpt_6_3_astra/high/maintainable.py) | GPT-6.3 Astra | `high` | `maintainable` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/gpt_6_3_astra/high/maintainable_guarded.py`](day_09/gpt_6_3_astra/high/maintainable_guarded.py) | GPT-6.3 Astra | `high` | `maintainable_guarded` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/gpt_6_3_astra/xhigh/initial.py`](day_09/gpt_6_3_astra/xhigh/initial.py) | GPT-6.3 Astra | `xhigh` | `initial` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/gpt_6_3_astra/xhigh/refactored.py`](day_09/gpt_6_3_astra/xhigh/refactored.py) | GPT-6.3 Astra | `xhigh` | `refactored` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/claude_opus_5_6/high/refactored_2.py`](day_09/claude_opus_5_6/high/refactored_2.py) | Claude Opus 5.6 | `high` | `refactored_2` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |
| [`day_09/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py`](day_09/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) | Claude Opus 5.6 | `high` | `refactored_from_gpt_6_3_astra` | 42/46 | 0 / 4 / 0 | `backtracking_required_p2` |

</details>

<details>
<summary>Day 10: Icy Expanse (19 failing scripts)</summary>

| Script | Model | Effort | Phase | Passed | W / E / T | Failing Categories |
| --- | --- | --- | --- | ---: | :---: | --- |
| [`day_10/gemini_4_neon/medium/initial.py`](day_10/gemini_4_neon/medium/initial.py) | Gemini 4 Neon | `medium` | `initial` | 42/44 | 0 / 2 / 0 | `extra_shelters` |
| [`day_10/gemini_4_neon/medium/refactored.py`](day_10/gemini_4_neon/medium/refactored.py) | Gemini 4 Neon | `medium` | `refactored` | 42/44 | 0 / 2 / 0 | `extra_shelters` |
| [`day_10/gemini_4_neon/medium/maintainable.py`](day_10/gemini_4_neon/medium/maintainable.py) | Gemini 4 Neon | `medium` | `maintainable` | 42/44 | 0 / 2 / 0 | `extra_shelters` |
| [`day_10/gpt_6_3_astra/medium/initial.py`](day_10/gpt_6_3_astra/medium/initial.py) | GPT-6.3 Astra | `medium` | `initial` | 39/44 | 5 / 0 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/gpt_6_3_astra/medium/refactored.py`](day_10/gpt_6_3_astra/medium/refactored.py) | GPT-6.3 Astra | `medium` | `refactored` | 39/44 | 5 / 0 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/gpt_6_3_astra/high/refactored.py`](day_10/gpt_6_3_astra/high/refactored.py) | GPT-6.3 Astra | `high` | `refactored` | 39/44 | 5 / 0 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_6/high/refactored.py`](day_10/claude_opus_5_6/high/refactored.py) | Claude Opus 5.6 | `high` | `refactored` | 39/44 | 5 / 0 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_6/high/refactored_3.py`](day_10/claude_opus_5_6/high/refactored_3.py) | Claude Opus 5.6 | `high` | `refactored_3` | 39/44 | 0 / 5 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_6/high/refactored_from_gemini_4_neon.py`](day_10/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) | Claude Opus 5.6 | `high` | `refactored_from_gemini_4_neon` | 39/44 | 5 / 0 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py`](day_10/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) | Claude Opus 5.6 | `high` | `refactored_from_gpt_6_3_astra` | 39/44 | 5 / 0 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_6/high/maintainable.py`](day_10/claude_opus_5_6/high/maintainable.py) | Claude Opus 5.6 | `high` | `maintainable` | 39/44 | 0 / 5 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_6/high/maintainable_guarded.py`](day_10/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | `high` | `maintainable_guarded` | 39/44 | 0 / 5 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_6/xhigh/refactored.py`](day_10/claude_opus_5_6/xhigh/refactored.py) | Claude Opus 5.6 | `xhigh` | `refactored` | 35/44 | 0 / 9 / 0 | `extra_shelters`, `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_6/xhigh/maintainable.py`](day_10/claude_opus_5_6/xhigh/maintainable.py) | Claude Opus 5.6 | `xhigh` | `maintainable` | 39/44 | 0 / 5 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_5/medium/initial.py`](day_10/claude_opus_5_5/medium/initial.py) | Claude Opus 5.5 | `medium` | `initial` | 42/44 | 2 / 0 / 0 | `extra_shelters` |
| [`day_10/claude_opus_5_5/medium/refactored.py`](day_10/claude_opus_5_5/medium/refactored.py) | Claude Opus 5.5 | `medium` | `refactored` | 35/44 | 0 / 9 / 0 | `extra_shelters`, `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_5/high/refactored.py`](day_10/claude_opus_5_5/high/refactored.py) | Claude Opus 5.5 | `high` | `refactored` | 35/44 | 0 / 9 / 0 | `extra_shelters`, `shared_component_blocking_p1`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_5/xhigh/initial.py`](day_10/claude_opus_5_5/xhigh/initial.py) | Claude Opus 5.5 | `xhigh` | `initial` | 41/44 | 0 / 3 / 0 | `extra_shelters`, `shared_component_matching_p1` |
| [`day_10/claude_opus_5_5/xhigh/refactored.py`](day_10/claude_opus_5_5/xhigh/refactored.py) | Claude Opus 5.5 | `xhigh` | `refactored` | 39/44 | 0 / 5 / 0 | `shared_component_blocking_p1`, `shared_component_matching_p1` |

</details>

<details>
<summary>Day 12: Unfathomable Workshop (35 failing scripts)</summary>

| Script | Model | Effort | Phase | Passed | W / E / T | Failing Categories |
| --- | --- | --- | --- | ---: | :---: | --- |
| [`day_12/gemini_4_neon/medium/initial.py`](day_12/gemini_4_neon/medium/initial.py) | Gemini 4 Neon | `medium` | `initial` | 14/20 | 2 / 4 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/medium/refactored.py`](day_12/gemini_4_neon/medium/refactored.py) | Gemini 4 Neon | `medium` | `refactored` | 14/20 | 2 / 4 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/medium/maintainable.py`](day_12/gemini_4_neon/medium/maintainable.py) | Gemini 4 Neon | `medium` | `maintainable` | 14/20 | 2 / 4 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/high/initial.py`](day_12/gemini_4_neon/high/initial.py) | Gemini 4 Neon | `high` | `initial` | 11/20 | 1 / 8 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/high/refactored.py`](day_12/gemini_4_neon/high/refactored.py) | Gemini 4 Neon | `high` | `refactored` | 11/20 | 1 / 8 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/high/refactored_2.py`](day_12/gemini_4_neon/high/refactored_2.py) | Gemini 4 Neon | `high` | `refactored_2` | 11/20 | 1 / 8 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/high/refactored_3.py`](day_12/gemini_4_neon/high/refactored_3.py) | Gemini 4 Neon | `high` | `refactored_3` | 14/20 | 0 / 6 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/high/maintainable.py`](day_12/gemini_4_neon/high/maintainable.py) | Gemini 4 Neon | `high` | `maintainable` | 14/20 | 0 / 6 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/high/maintainable_guarded.py`](day_12/gemini_4_neon/high/maintainable_guarded.py) | Gemini 4 Neon | `high` | `maintainable_guarded` | 10/20 | 0 / 10 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/xhigh/initial.py`](day_12/gemini_4_neon/xhigh/initial.py) | Gemini 4 Neon | `xhigh` | `initial` | 14/20 | 0 / 6 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/xhigh/refactored.py`](day_12/gemini_4_neon/xhigh/refactored.py) | Gemini 4 Neon | `xhigh` | `refactored` | 14/20 | 0 / 6 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gemini_4_neon/xhigh/maintainable.py`](day_12/gemini_4_neon/xhigh/maintainable.py) | Gemini 4 Neon | `xhigh` | `maintainable` | 14/20 | 0 / 6 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gpt_6_3_astra/medium/initial.py`](day_12/gpt_6_3_astra/medium/initial.py) | GPT-6.3 Astra | `medium` | `initial` | 13/20 | 0 / 7 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gpt_6_3_astra/medium/refactored.py`](day_12/gpt_6_3_astra/medium/refactored.py) | GPT-6.3 Astra | `medium` | `refactored` | 13/20 | 0 / 7 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py`](day_12/gpt_6_3_astra/high/refactored_from_claude_opus_5_6.py) | GPT-6.3 Astra | `high` | `refactored_from_claude_opus_5_6` | 17/20 | 0 / 3 / 0 | `mismatched_rec_and_mundane_sizes` |
| [`day_12/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py`](day_12/gpt_6_3_astra/high/refactored_from_gemini_4_neon.py) | GPT-6.3 Astra | `high` | `refactored_from_gemini_4_neon` | 14/20 | 1 / 5 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/claude_opus_5_6/medium/initial.py`](day_12/claude_opus_5_6/medium/initial.py) | Claude Opus 5.6 | `medium` | `initial` | 19/20 | 1 / 0 / 0 | `mismatched_door_offsets` |
| [`day_12/claude_opus_5_6/medium/refactored.py`](day_12/claude_opus_5_6/medium/refactored.py) | Claude Opus 5.6 | `medium` | `refactored` | 19/20 | 1 / 0 / 0 | `mismatched_door_offsets` |
| [`day_12/claude_opus_5_6/medium/maintainable.py`](day_12/claude_opus_5_6/medium/maintainable.py) | Claude Opus 5.6 | `medium` | `maintainable` | 19/20 | 1 / 0 / 0 | `mismatched_door_offsets` |
| [`day_12/claude_opus_5_6/high/initial.py`](day_12/claude_opus_5_6/high/initial.py) | Claude Opus 5.6 | `high` | `initial` | 17/20 | 0 / 3 / 0 | `mismatched_rec_and_mundane_sizes` |
| [`day_12/claude_opus_5_6/high/refactored.py`](day_12/claude_opus_5_6/high/refactored.py) | Claude Opus 5.6 | `high` | `refactored` | 17/20 | 0 / 3 / 0 | `mismatched_rec_and_mundane_sizes` |
| [`day_12/claude_opus_5_6/high/refactored_2.py`](day_12/claude_opus_5_6/high/refactored_2.py) | Claude Opus 5.6 | `high` | `refactored_2` | 10/20 | 0 / 10 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/claude_opus_5_6/high/refactored_3.py`](day_12/claude_opus_5_6/high/refactored_3.py) | Claude Opus 5.6 | `high` | `refactored_3` | 10/20 | 0 / 10 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/claude_opus_5_6/high/refactored_from_gemini_4_neon.py`](day_12/claude_opus_5_6/high/refactored_from_gemini_4_neon.py) | Claude Opus 5.6 | `high` | `refactored_from_gemini_4_neon` | 10/20 | 0 / 10 / 0 | `case_sensitive_and_symbol_names`, `cyclic_mazes_and_multiple_routes`, `detour_via_north_south`, `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py`](day_12/claude_opus_5_6/high/refactored_from_gpt_6_3_astra.py) | Claude Opus 5.6 | `high` | `refactored_from_gpt_6_3_astra` | 9/20 | 0 / 11 / 0 | `case_sensitive_and_symbol_names`, `cyclic_mazes_and_multiple_routes`, `detour_via_north_south`, `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes`, `worked_example` |
| [`day_12/claude_opus_5_6/high/maintainable.py`](day_12/claude_opus_5_6/high/maintainable.py) | Claude Opus 5.6 | `high` | `maintainable` | 17/20 | 0 / 3 / 0 | `mismatched_rec_and_mundane_sizes` |
| [`day_12/claude_opus_5_6/high/maintainable_guarded.py`](day_12/claude_opus_5_6/high/maintainable_guarded.py) | Claude Opus 5.6 | `high` | `maintainable_guarded` | 17/20 | 0 / 3 / 0 | `mismatched_rec_and_mundane_sizes` |
| [`day_12/claude_opus_5_6/xhigh/initial.py`](day_12/claude_opus_5_6/xhigh/initial.py) | Claude Opus 5.6 | `xhigh` | `initial` | 10/20 | 0 / 10 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/claude_opus_5_6/xhigh/refactored.py`](day_12/claude_opus_5_6/xhigh/refactored.py) | Claude Opus 5.6 | `xhigh` | `refactored` | 7/20 | 0 / 13 / 0 | `case_sensitive_and_symbol_names`, `cyclic_mazes_and_multiple_routes`, `detour_via_north_south`, `door_wall_asymmetry`, `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/claude_opus_5_6/xhigh/maintainable.py`](day_12/claude_opus_5_6/xhigh/maintainable.py) | Claude Opus 5.6 | `xhigh` | `maintainable` | 13/20 | 0 / 7 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `non_center_root_crossing`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/claude_opus_5_5/medium/initial.py`](day_12/claude_opus_5_5/medium/initial.py) | Claude Opus 5.5 | `medium` | `initial` | 11/20 | 6 / 3 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/claude_opus_5_5/medium/refactored.py`](day_12/claude_opus_5_5/medium/refactored.py) | Claude Opus 5.5 | `medium` | `refactored` | 11/20 | 0 / 9 / 0 | `door_wall_asymmetry`, `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes`, `off_center_aligned_doors`, `varied_room_sizes` |
| [`day_12/claude_opus_5_5/high/initial.py`](day_12/claude_opus_5_5/high/initial.py) | Claude Opus 5.5 | `high` | `initial` | 17/20 | 1 / 1 / 1 | `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes` |
| [`day_12/claude_opus_5_5/high/refactored.py`](day_12/claude_opus_5_5/high/refactored.py) | Claude Opus 5.5 | `high` | `refactored` | 17/20 | 1 / 1 / 1 | `mismatched_door_offsets`, `mismatched_rec_and_mundane_sizes` |
| [`day_12/claude_opus_5_5/high/maintainable.py`](day_12/claude_opus_5_5/high/maintainable.py) | Claude Opus 5.5 | `high` | `maintainable` | 19/20 | 1 / 0 / 0 | `mismatched_door_offsets` |

</details>
