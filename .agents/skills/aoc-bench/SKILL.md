---
name: aoc-bench
description: >
  Run a two-phase Advent of Code model benchmark comparing Gemini 4 Neon and
  Claude Opus 5.5 (via claudeAgent) at a configurable effort tier (default
  high) on a puzzle day. Fetches the problem and input, dispatches isolated
  delegates for initial working solutions (Part 1 then Part 2), verifies
  answers centrally against AoC, runs a fresh refactoring pass per (model,
  effort) run, records timings and hygiene metrics in results.json, and
  archives both initial.py and refactored.py. Use when the user asks to run,
  benchmark, or archive an Advent of Code day.
argument-hint: "[DAY] [--year YYYY] [--effort EFFORT]"
---

# Advent of Code Model Benchmark

Run a controlled two-phase benchmark comparing **Gemini 4 Neon** (`antigravity`,
`thought_level: <effort>`) and **Claude Opus 5.5** (`claudeAgent`,
`effort: <effort>`) on an Advent of Code puzzle, archiving both `initial.py` and
`refactored.py` per `(model, effort)` run in the local solutions repository.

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
- Default `<effort>`: `high` (override when running an alternative tier such as
  `xhigh`)
- Models (API `model` ID → snake_case `<model_dir>`):
  - `gemini-4-neon` (`gemini_4_neon`) – `providerInstanceId: "antigravity"`, `model: "gemini-4-neon"`, `options: {"thought_level": "<effort>"}`
  - `claude-opus-5-5` (`claude_opus_5_5`) – `providerInstanceId: "claudeAgent"`, `model: "claude-opus-5-5"`, `options: {"effort": "<effort>"}`

## Guardrails

- **Coordinator owns all AoC HTTP traffic** – subagents never fetch from or
  submit to `adventofcode.com`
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

## Stage 0: Fetch Puzzle and Check Auth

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

Ensure `orchestrator_capabilities` has been called once in this thread before
calling `delegate_task`. Create `<day_dir>/<model_dir>/<effort>` for each
`(model, effort)` run (by default `<day_dir>/gemini_4_neon/high` and
`<day_dir>/claude_opus_5_5/high`).

## Stage 1: Phase 1 – Initial Working Solutions

### Part 1

Dispatch both models in parallel with `delegate_task` (`mode: "async"`,
`isolation: "shared"`, `role: "implementation"`). Note the start timestamp for
each delegate so wall-clock duration can be recorded.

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

1. Run `aoc.py eval --script <day_dir>/<model_dir>/<effort>/initial.py --input <day_dir>/input.txt --part 1`.
2. If Part 1 is not yet verified, submit via
   `aoc.py submit --part 1 --answer <val>`.
   - If `correct`, `aoc.py` refreshes `problem.txt` with Part 2 automatically;
     immediately launch that model's Part 2 delegate.
   - If `wrong`, record the attempt and AoC hint (`too_high`/`too_low`); let the
     other model finish or give the failing model one follow-up `delegate_task`
     with the hint (respecting `wait_seconds` before re-submitting).
3. Once Part 1 is verified, grade the other model locally against the confirmed
   answer. If its first attempt is wrong, give it one follow-up `delegate_task`
   saying its answer was incorrect (plus `too_high`/`too_low` if comparable)
   before moving it to Part 2.

### Part 2

As soon as a model passes Part 1 and `problem.txt` has Part 2 unlocked, launch a
new `delegate_task` for that model (`mode: "async"`, `isolation: "shared"`,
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

Verify the first Part 2 candidate via `eval --part both` and `submit --part 2`,
then grade the slower model locally (allowing one retry if wrong).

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
> returns `<PART2_ANSWER>`, and briefly summarise what you changed and why.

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

## Stage 3: Compare and Commit

1. Present a compact summary table comparing each `(model, effort)` run across
   `initial` and `refactored`: correctness, attempts, solve wall time, script
   runtime (ms), line count, and `ruff` diagnostics.
2. Add brief, concrete observations contrasting their algorithms, style, and
   whether Phase 2 genuinely improved readability/speed or over-engineered it.
3. Remove the temporary `<day_dir>/problem_part1.txt` (since `problem.txt` now
   contains both parts), refresh `README.md` via
   `uv run python .agents/skills/aoc-bench/scripts/aoc.py summary --year <YEAR> --write`,
   then commit the day's files in the repository using conventional commits
   (e.g. `feat: Add 2026 day 01 benchmark solutions`), without pushing unless the
   user explicitly asks.

To re-benchmark already-archived days under an updated harness while preserving
recorded wall times, attempt counts, providers, and notes, run
`uv run python .agents/skills/aoc-bench/scripts/aoc.py retime --year <YEAR> [--day <DAY>]`.
