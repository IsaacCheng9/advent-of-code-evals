---
name: aoc-bench
description: >
  Run a two-phase Advent of Code model benchmark comparing Claude Opus 5.5
  and 5.6 (via claudeAgent at medium, high, and xhigh), Gemini 4 Neon (via
  antigravity at medium, high, and xhigh), and GPT-6.3 Astra (via codex at
  medium, high, and xhigh) on a puzzle day. Supports fresh days
  (fetching problem and input, verifying against AoC) and offline backfills of
  already-solved days (regenerating problem_part1.txt locally without Part 2
  leakage and grading against verified_answers in results.json). Dispatches
  isolated delegates for initial working solutions (Part 1 then Part 2) and a
  fresh refactoring pass per (model, effort) run, records timings and hygiene
  metrics in results.json, and archives both initial.py and refactored.py. Use
  when the user asks to run, benchmark, backfill, or archive an Advent of Code
  day.
argument-hint: "[DAY] [--year YYYY] [--effort medium|high|xhigh]"
---

# Advent of Code Model Benchmark

Run a controlled two-phase benchmark comparing **Claude Opus 5.5** and
**5.6** (`claudeAgent`, `effort: medium | high | xhigh`), **Gemini 4 Neon**
(`antigravity`, `thought_level: medium | high | xhigh`), and **GPT-6.3 Astra**
(`codex`, `reasoningEffort: medium | high | xhigh`) on an Advent of Code
puzzle, archiving both `initial.py` and `refactored.py` per `(model, effort)`
run in the local solutions repository.

## Constants

- Repository: resolved automatically by `aoc.py` relative to itself (the
  `advent-of-code-evals` root)
- Helper CLI: `uv run python .agents/skills/aoc-bench/scripts/aoc.py` (or
  `uv run --project <repo> python ~/.agents/skills/aoc-bench/scripts/aoc.py`
  when invoked outside the repo) so `eval` and `ruff` run inside the repo's
  UV-managed Python 3.15 environment (run `uv sync` once first)
- Layout and schema: solutions live under `<day_dir>/<model_dir>/<effort>/`
  (snake_case `<model_dir>`, lowercase `<effort>` matching the API option value)
  and metrics are keyed as `models.<model>.<effort>` in `results.json`
- Canonical benchmark matrix (`BENCHMARK_CONFIGS` in `aoc.py` – 12 active
  `(model, effort)` configurations):
  - `claude-opus-5-5` (`claude_opus_5_5`) – `providerInstanceId: "claudeAgent"`,
    `model: "claude-opus-5-5"`, `options: {"effort": "<effort>"}` for `<effort>`
    in `medium`, `high`, `xhigh`
  - `claude-opus-5-6` (`claude_opus_5_6`) – `providerInstanceId: "claudeAgent"`,
    `model: "claude-opus-5-6"`, `options: {"effort": "<effort>"}` for `<effort>`
    in `medium`, `high`, `xhigh`
  - `gemini-4-neon` (`gemini_4_neon`) – `providerInstanceId: "antigravity"`,
    `model: "gemini-4-neon"`, `options: {"thought_level": "<effort>"}` for
    `<effort>` in `medium`, `high`, `xhigh`
  - `gpt-6.3-astra` (`gpt_6_3_astra`) – `providerInstanceId: "codex"`,
    `model: "gpt-6.3-astra"`, `options: {"reasoningEffort": "<effort>"}` for
    `<effort>` in `medium`, `high`, `xhigh` (directory
    `gpt_6_3_astra/{medium,high,xhigh}`)
- Default single-tier `<effort>`: `high` (override with `medium` or `xhigh`, or
  run the full 12-config matrix)

## Guardrails

- **Coordinator owns all AoC HTTP traffic** – subagents never fetch from or
  submit to `adventofcode.com`; on backfills of already-solved days, the
  coordinator stays completely offline too
- **No cross-model peeking or Part 2 leakage** – Part 1 subagents read only
  `<day_dir>/problem_part1.txt`, `<day_dir>/input.txt`, and their own
  `<day_dir>/<model_dir>/<effort>/` folder (never `problem.txt`, `results.json`,
  or sibling model or effort folders, and never search the web); Part 2 and
  Phase 2 subagents read `<day_dir>/problem.txt`
- **Never cancel the slower model** – once the first answer is verified against
  AoC, grade the second model locally via `eval` so every run produces complete
  data
- **Respect wrong-submission caps** – `aoc.py submit` caps wrong guesses at 2
  per part and caches rejected answers; never pass `--force` without asking the
  user
- **Never overwrite `initial.py` during Phase 2** – Phase 2 writes exclusively
  to `refactored.py`
- **Never commit puzzle text or inputs** – `problem.txt` and `input.txt` are
  git-ignored, so a fresh clone or worktree lacks them. Copy them from the main
  checkout. If no copy exists, re-run `fetch`, which is the one exception to
  staying offline on backfills

## Stage 0: Fetch Puzzle or Prepare Offline Backfill

### Fresh Day

Run:

```bash
uv run python .agents/skills/aoc-bench/scripts/aoc.py fetch [--year YYYY] [--day D]
```

If this returns `auth_required` or `cookie_missing`:

1. Call `request_secret` with `label: "Advent of Code session cookie"`,
   `url: "https://adventofcode.com"`, `delivery: "file"`, asking for the
   `session` cookie value from browser DevTools.
2. Save the trimmed value to `<repo>/.config/cookie` (`chmod 600`) and delete
   any temporary secret file if still present.
3. Re-run `aoc.py fetch`.

### Backfilling Already-Solved Days

When `<day_dir>/problem.txt`, `<day_dir>/input.txt`, and `verified_answers` in
`<day_dir>/results.json` already exist (for example when adding a new `(model,
effort)` configuration such as `claude-opus-5-5/medium` or
`gemini-4-neon/xhigh`), do **not** call `aoc.py fetch` or submit to
`adventofcode.com`. Instead, regenerate `<day_dir>/problem_part1.txt` offline
from `<day_dir>/problem.txt`:

```bash
uv run python .agents/skills/aoc-bench/scripts/aoc.py prepare-part1 --year <YEAR> [--day <DAY>] [--force]
```

`prepare-part1` splits `problem.txt` before the standalone `--- Part Two ---`
header (or keeps the whole text if no Part Two header exists), preventing Part
2 leakage to Part 1 delegates without touching `adventofcode.com`. It skips
existing `problem_part1.txt` files unless `--force` is passed.

Ensure `orchestrator_capabilities` has been called once in this thread before
calling `delegate_task`. Create `<day_dir>/<model_dir>/<effort>` for each
`(model, effort)` configuration being run (for example
`claude_opus_5_5/{medium,high,xhigh}`, `claude_opus_5_6/{medium,high,xhigh}`,
`gemini_4_neon/{medium,high,xhigh}`, and
`gpt_6_3_astra/{medium,high,xhigh}`).

## Stage 1: Phase 1 – Initial Working Solutions

### Part 1

Dispatch target `(model, effort)` configurations in parallel with
`delegate_task` (`mode: "async"`, `isolation: "shared"`,
`role: "implementation"`). Note the start timestamp for each delegate so
wall-clock duration can be recorded.

Prompt template for Part 1:

> Solve Advent of Code <YEAR> Day <DAY> Part 1.
>
> Read `<day_dir>/problem_part1.txt` and `<day_dir>/input.txt`. Do not read any
> other files in `<day_dir>` (including `problem.txt`, `results.json`, or any
> other model or effort folders) and do not search the web.
>
> Write a standalone Python 3.15 script to
> `<day_dir>/<model_dir>/<effort>/initial.py` that exposes:
> - `part_one(text: str) -> int | str`
> - `part_two(text: str) -> int | str` (return `None` for now)
>
> Verify `part_one` against every example in `problem_part1.txt`, run it on
> `input.txt`, and report your Part 1 answer and a brief summary of your
> approach.

When a delegate finishes Part 1:

1. Run `aoc.py eval --script <day_dir>/<model_dir>/<effort>/initial.py --input <day_dir>/input.txt --part 1` (pass `--expected-1 <PART1_ANSWER>` when `verified_answers["1"]` is already known).
2. If Part 1 is not yet verified in `results.json`, submit via
   `aoc.py submit --part 1 --answer <val>`.
   - If `correct`, `aoc.py` refreshes `problem.txt` with Part 2 automatically;
     immediately launch that configuration's Part 2 delegate (unless this is a
     Part 1-only finale day).
   - If `wrong`, record the attempt and AoC hint (`too_high`/`too_low`); let the
     other configurations finish or give the failing configuration one follow-up
     `delegate_task` with the hint (respecting `wait_seconds` before
     re-submitting).
3. When `verified_answers["1"]` is already in `results.json` (on backfills or
   for subsequent configurations on a fresh day), grade locally against
   `verified_answers["1"]` without submitting to AoC. If a configuration's first
   attempt is wrong, give it one follow-up `delegate_task` saying its answer was
   incorrect (plus `too_high`/`too_low` if numeric and comparable) before moving
   it to Part 2.

### Part 2

Skip this subsection on **Part 1-only finale days** (such as Day 12, where
`results.json`'s `verified_answers` has only key `"1"` and the `--- Part Two ---`
section in `problem.txt` is story text with no puzzle answer): keep
`part_two(text: str)` returning `None`, record Phase 1 with `--attempts-p1 <n1>`
only (omitting `--attempts-p2`), and move straight to Stage 2.

On standard two-part days, as soon as a configuration passes Part 1 and
`problem.txt` has Part 2 unlocked, launch a new `delegate_task` for that
configuration (`mode: "async"`, `isolation: "shared"`,
`role: "implementation"`):

> Solve Advent of Code <YEAR> Day <DAY> Part 2.
>
> Read `<day_dir>/problem.txt` (now containing Part 2), `<day_dir>/input.txt`,
> and your own `<day_dir>/<model_dir>/<effort>/initial.py`. Do not read
> `results.json` or any sibling model or effort directory, and do not search the
> web.
>
> Update `<day_dir>/<model_dir>/<effort>/initial.py` to implement
> `part_two(text: str)` while keeping `part_one(text: str)` working and
> returning the verified Part 1 answer `<PART1_ANSWER>`. Verify `part_two`
> against any Part 2 examples in `problem.txt`, run it on `input.txt`, and
> report your Part 2 answer and approach.

Verify the first Part 2 candidate via `eval --part both` and `submit --part 2`
when `verified_answers["2"]` is not yet known; on backfills and for remaining
configurations once verified, grade locally against `verified_answers["2"]`
(allowing one retry if wrong).

`eval` and `record` run 1 warmup plus 20 timed iterations per part by default
(`--warmup`, `--runs`), executing the script as a fresh module every time and
reporting the median, an exact 95% CI, mean, and min. Slow scripts are capped
automatically: 3 runs if the first timed run exceeds 500 ms, and timing stops
immediately after any call exceeding 2 s (promoting a slow warmup call to the
sole sample). Heavy import-time precomputation reruns on every iteration and
counts against the subprocess `--timeout` (default 60 s), although it is
excluded from the timed window.

Once each model has a working `initial.py`, record Phase 1 metrics:

```bash
uv run python .agents/skills/aoc-bench/scripts/aoc.py record \
  --year <YEAR> --day <DAY> \
  --model <model> --effort <effort> --provider <provider> \
  --phase initial \
  --script <day_dir>/<model_dir>/<effort>/initial.py \
  --wall-seconds <secs> --attempts-p1 <n1> --attempts-p2 <n2>
```

## Stage 2: Phase 2 – Refactoring Pass

Once both verified answers are known and a model's `initial.py` is recorded,
launch a **fresh** `delegate_task` for that model (`mode: "async"`,
`isolation: "shared"`, `role: "implementation"`). Keep the prompt intentionally
light so each model reveals its own refactoring taste rather than following a
prescriptive style checklist:

> Refactor your working Advent of Code <YEAR> Day <DAY> solution for clarity,
> readability, and performance.
>
> Read `<day_dir>/problem.txt`, `<day_dir>/input.txt`, and your own
> `<day_dir>/<model_dir>/<effort>/initial.py`. Do not modify `initial.py`, do
> not inspect sibling model or effort directories or `results.json`, and do not
> search the web.
>
> Write the refactored standalone Python 3.15 solution to
> `<day_dir>/<model_dir>/<effort>/refactored.py`, preserving the
> `part_one(text: str)` and `part_two(text: str)` interface. Verify against
> `<day_dir>/input.txt` that `part_one` returns `<PART1_ANSWER>` and `part_two`
> returns `<PART2_ANSWER>` (or `None` on Part 1-only finale days), and briefly
> summarise what you changed and why.

When each Phase 2 delegate finishes, verify and log it:

```bash
uv run python .agents/skills/aoc-bench/scripts/aoc.py record \
  --year <YEAR> --day <DAY> \
  --model <model> --effort <effort> --provider <provider> \
  --phase refactored \
  --script <day_dir>/<model_dir>/<effort>/refactored.py \
  --wall-seconds <secs>
```

If `refactored.py` regresses on either part, report the regression clearly (or
give one fix delegate if requested) rather than overwriting `initial.py`.

### Repeat Refactors (Optional)

To measure how much one configuration varies between runs, repeat Phase 2 from
the same `initial.py` with the same prompt and record the results as
`refactored_2` and `refactored_3`:

1. Stage each repeat in its own directory outside the repository, containing
   only `problem.txt`, `input.txt`, and the configuration's `initial.py`, so no
   run can see an earlier refactor. Point the prompt's paths at that directory
   and add: 'Do not read any other solution files, including those in the
   repository's `<YEAR>/` directory.'
2. Archive the outputs verbatim as `refactored_2.py` and `refactored_3.py`
   beside the original `refactored.py`.
3. Record them one at a time with `--phase refactored_2` and
   `--phase refactored_3` while no delegates are running, since other load on
   the machine skews the timings.

Repeats are included in `retime` but never change the leaderboard, which always
uses `refactored`.

### Cross-Model Swap Refactors (Optional)

To separate refactorer skill from starting-code anchoring, have each model
refactor another model's `initial.py` at the same effort using the standard
Phase 2 prompt and record the result as `refactored_from_<source_model_dir>`:

1. Stage each swap in an opaque directory outside the repository containing
   only `problem.txt`, `input.txt`, and the source model's `initial.py`, with
   no model names in the directory path or prompt so the refactorer is blind to
   whose code it is editing. Add: 'Do not read any other solution files,
   including those in the repository's `<YEAR>/` directory.'
2. Archive the output verbatim under the refactoring model's directory as
   `refactored_from_<source_model_dir>.py` beside its own `refactored.py`.
3. Record runs sequentially while no delegates are running with
   `--phase refactored_from_<source_model_dir>`. `record` requires both the
   refactorer's own `refactored` baseline and the source model's `initial`
   entry at that effort, and rejects self-swaps.

Swaps are included in `retime` and ignored by `summary`, so the leaderboard
stays unchanged.

### Maintainability Ablation Refactors (Optional)

To test prompt ablations from each model's own `initial.py` without touching
the leaderboard, record the archived script with `--phase maintainable` or
`--phase maintainable_guarded` (for the runtime-floor guarded variant):

1. Stage each run in an opaque directory outside the repository containing only
   `problem.txt`, `input.txt`, and that configuration's `initial.py`, forbidding
   reads of `<YEAR>/` or `results.json`.
2. Archive the output verbatim as `maintainable.py` or `maintainable_guarded.py`
   beside `initial.py`.
3. Record runs sequentially while no delegates are running with
   `--phase maintainable` or `--phase maintainable_guarded`. `record` requires
   the configuration's `initial` entry to exist first.

Ablation phases are included in `retime` and ignored by `summary`.

## Stage 3: Compare and Commit

1. Present a compact summary table comparing each `(model, effort)` run across
   `initial` and `refactored`: correctness, attempts, solve wall time, script
   runtime (ms), line count, and `ruff` diagnostics.
2. Add brief, concrete observations contrasting their algorithms, style, and
   whether Phase 2 genuinely improved readability/speed or over-engineered it.
3. Remove the temporary `<day_dir>/problem_part1.txt` once all target
   configurations for the day are complete (since `problem.txt` already contains
   the full statement), refresh the leaderboard in `README.md` and
   the per-day tables in `<YEAR>/README.md` via
   `uv run python .agents/skills/aoc-bench/scripts/aoc.py summary --year <YEAR> --write`,
   then commit the day's files in the repository using conventional commits
   (e.g. `feat: Add 2026 day 01 benchmark solutions`), without pushing unless the
   user explicitly asks.

To re-benchmark already-archived days under an updated harness while preserving
recorded wall times, attempt counts, providers, and notes, run
`uv run python .agents/skills/aoc-bench/scripts/aoc.py retime --year <YEAR> [--day <DAY>]`.
