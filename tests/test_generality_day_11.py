"""Unit tests for the Advent of Code 2026 Day 11 generality audit spec."""

from __future__ import annotations

import random
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generality.days import discover_days
from scripts.generality.days.day_11 import (
    TARGET_ITEM,
    WORKED_EXAMPLE,
    Instruction,
    build_cases,
    execute_program,
    get_spec,
    oracle_part_one,
    oracle_part_two,
    parse_program,
    preimage_intervals,
)
from scripts.generality.runner import validate_day_spec

# All 40 location IDs listed verbatim in 2026/day_11/problem.txt lines 59-62.
WORKED_EXAMPLE_LOCATION_IDS = (
    412,
    415,
    416,
    421,
    422,
    423,
    424,
    429,
    430,
    433,
    438,
    441,
    442,
    447,
    448,
    449,
    450,
    455,
    456,
    459,
    460,
    463,
    464,
    469,
    470,
    471,
    472,
    477,
    478,
    481,
    486,
    489,
    490,
    495,
    496,
    497,
    498,
    503,
    504,
    507,
)


def _independent_forward_step(
    acc: int,
    line: str,
    *,
    mutate_lt_to_le: bool = False,
    mutate_gt_to_ge: bool = False,
) -> int:
    """Evaluate one raw Day 11 line using independent string parsing.

    Args:
        acc: Current integer accumulator value.
        line: Single stripped instruction line.
        mutate_lt_to_le: If True, evaluate '<' guards as '<=' instead.
        mutate_gt_to_ge: If True, evaluate '>' guards as '>=' instead.

    Returns:
        Updated integer accumulator value after the instruction.
    """
    if " if acc " in line:
        expr, cond = line.split(" if acc ", maxsplit=1)
        op, thresh_str = cond.split(" ", maxsplit=1)
        thresh = int(thresh_str)
        if op == "<":
            if not (acc <= thresh if mutate_lt_to_le else acc < thresh):
                return acc
        elif op == ">":
            if not (acc >= thresh if mutate_gt_to_ge else acc > thresh):
                return acc
        else:
            raise AssertionError(f"Unexpected comparator {op!r}")
    else:
        expr = line

    rhs = expr.removeprefix("acc = ")
    if rhs.startswith("acc + "):
        return acc + int(rhs.removeprefix("acc + "))
    if rhs.endswith(" - acc"):
        return int(rhs.removesuffix(" - acc")) - acc
    raise AssertionError(f"Unexpected expression {expr!r}")


def _independent_run(
    text: str,
    start: int,
    *,
    mutate_lt_to_le: bool = False,
    mutate_gt_to_ge: bool = False,
) -> int:
    """Run a Day 11 program forward using independent line parsing."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    acc = start
    for line in lines:
        acc = _independent_forward_step(
            acc,
            line,
            mutate_lt_to_le=mutate_lt_to_le,
            mutate_gt_to_ge=mutate_gt_to_ge,
        )
    return acc


def _brute_force_count(
    text: str,
    lo: int,
    hi: int,
    *,
    target: int = TARGET_ITEM,
    mutate_lt_to_le: bool = False,
    mutate_gt_to_ge: bool = False,
) -> int:
    """Count inputs in [lo, hi] whose forward execution produces target."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    count = 0
    for start in range(lo, hi + 1):
        acc = start
        for line in lines:
            acc = _independent_forward_step(
                acc,
                line,
                mutate_lt_to_le=mutate_lt_to_le,
                mutate_gt_to_ge=mutate_gt_to_ge,
            )
        if acc == target:
            count += 1
    return count


def _expand_intervals(intervals: list[tuple[int, int]]) -> list[int]:
    """Expand a small list of inclusive intervals into sorted integers."""
    values: list[int] = []
    for lo, hi in intervals:
        values.extend(range(lo, hi + 1))
    return values


def test_discover_days_loads_day_11() -> None:
    """Verify discover_days() loads Day 11 with expected metadata."""
    specs = discover_days()
    assert 11 in specs
    spec = specs[11]
    assert spec.day == 11
    assert spec.title == "Sprawling Warehouse"
    assert spec.part_two_is_none is False
    assert spec == get_spec()


def test_validate_day_spec_passes() -> None:
    """Verify validate_day_spec() passes against real input and results."""
    spec = get_spec()
    cases = validate_day_spec(spec, REPO_ROOT)
    assert cases == build_cases()
    assert len(cases) > 0

    raw_input = (REPO_ROOT / "2026" / "day_11" / "input.txt").read_text(
        encoding="utf-8"
    )
    assert oracle_part_one(raw_input) == 2202994580
    assert oracle_part_two(raw_input) == 192020677947256


def test_worked_example_and_all_40_location_ids() -> None:
    """Verify worked example answers and every listed location ID in prose."""
    assert oracle_part_one(WORKED_EXAMPLE) == 3545
    assert oracle_part_two(WORKED_EXAMPLE) == 40
    assert _independent_run(WORKED_EXAMPLE, TARGET_ITEM) == 3545

    program = parse_program(WORKED_EXAMPLE)
    assert len(WORKED_EXAMPLE_LOCATION_IDS) == 40
    for loc_id in WORKED_EXAMPLE_LOCATION_IDS:
        assert execute_program(program, loc_id) == TARGET_ITEM
        assert _independent_run(WORKED_EXAMPLE, loc_id) == TARGET_ITEM

    intervals = preimage_intervals(WORKED_EXAMPLE)
    assert tuple(_expand_intervals(intervals)) == WORKED_EXAMPLE_LOCATION_IDS


def test_build_cases_deterministic_and_complete() -> None:
    """Verify build_cases() is deterministic and covers all required suites."""
    first = build_cases()
    second = build_cases()
    assert first == second

    by_id = {case.case_id: case for case in first}
    assert len(by_id) == len(first)
    assert {case.tier for case in first} == {"tier1", "tier2"}
    assert {case.part for case in first} == {1, 2}

    assert by_id["t1_worked_example_p1"].expected == "3545"
    assert by_id["t1_worked_example_p2"].expected == "40"

    tier1_categories = {case.category for case in first if case.tier == "tier1"}
    assert {"worked_example", "standard_seeded"} <= tier1_categories

    tier2_categories = {case.category for case in first if case.tier == "tier2"}
    expected_tier2 = {
        "unconditional_only",
        "zero_solutions_p2",
        "exact_boundary_eq_y",
        "negative_location_ids",
        "huge_constants",
        "zero_and_self_inverse",
        "deep_interval_merging",
        "scaling_stress",
    }
    assert expected_tier2 <= tier2_categories


def test_oracle_part_two_matches_brute_force_over_bounded_range() -> None:
    """Cross-check oracle_part_two against brute force over [-4000, 4000]."""
    handcrafted = [
        WORKED_EXAMPLE,
        "acc = acc + 0\n",
        "acc = 0 - acc\n",
        "acc = acc + 0 if acc < 2026\n",
        "acc = acc + -10 if acc < 2030\n",
        "acc = acc + 10 if acc > 2020\n",
        "acc = 2000 - acc if acc > 1000\n",
        "acc = acc + 5 if acc < 2026\nacc = 4060 - acc if acc < 2026\n",
        "acc = acc + -5 if acc > 2026\nacc = 4040 - acc if acc > 2026\n",
        (
            "acc = acc + 2500\n"
            "acc = acc + 15 if acc < 100\n"
            "acc = 210 - acc if acc > 95\n"
            "acc = acc + 1930\n"
        ),
        ("acc = 4052 - acc if acc > 2026\nacc = 4051 - acc if acc < 2026\n"),
    ]

    # Add seeded random small programs whose preimages fit in [-4000, 4000].
    rng = random.Random(20261199)
    random_programs: list[str] = []
    for _ in range(12):
        lines: list[str] = []
        # End near 0..2026 with small offsets so all preimages stay bounded.
        num_ops = rng.randint(4, 9)
        for step in range(num_ops):
            kind = rng.choice(("add", "sub"))
            if kind == "add":
                val = rng.randint(-120, 120)
                body = f"acc = acc + {val}"
            else:
                val = rng.randint(-600, 600)
                body = f"acc = {val} - acc"
            if rng.random() < 0.7:
                cmp_op = rng.choice(("<", ">"))
                thresh = rng.randint(-500, 500)
                lines.append(f"{body} if acc {cmp_op} {thresh}")
            else:
                lines.append(body)
        # Shift into 2026 neighborhood at the final step.
        lines.append(f"acc = acc + {2026 - rng.randint(-100, 100)}")
        random_programs.append("\n".join(lines) + "\n")

    for text in handcrafted + random_programs:
        intervals = preimage_intervals(text)
        # Confirm every interval lies strictly inside the brute-force window.
        for lo, hi in intervals:
            assert -4000 <= lo <= hi <= 4000

        expected_p1 = _independent_run(text, TARGET_ITEM)
        expected_p2 = _brute_force_count(text, -4000, 4000)
        assert oracle_part_one(text) == expected_p1
        assert oracle_part_two(text) == expected_p2


def test_tier2_stress_invariants() -> None:
    """Verify domain-specific invariants for every Tier 2 stress category."""
    cases = build_cases()
    by_id = {case.case_id: case for case in cases}

    # 1. zero_solutions_p2 genuinely returns "0" with empty preimages.
    zero_p2_cases = [
        case
        for case in cases
        if case.category == "zero_solutions_p2" and case.part == 2
    ]
    assert len(zero_p2_cases) >= 2
    for case in zero_p2_cases:
        assert case.expected == "0"
        assert oracle_part_two(case.text) == 0
        assert preimage_intervals(case.text) == []

    # 2. negative_location_ids have non-empty, strictly negative preimages.
    neg_p2_cases = [
        case
        for case in cases
        if case.category == "negative_location_ids" and case.part == 2
    ]
    assert len(neg_p2_cases) >= 2
    for case in neg_p2_cases:
        intervals = preimage_intervals(case.text)
        assert len(intervals) > 0
        assert all(lo <= hi < 0 for lo, hi in intervals)
        assert int(case.expected or "0") > 0

    # 3. exact_boundary_eq_y changes P1 and P2 under <= / >= mutation.
    lt_text = by_id["t2_boundary_lt_eq_y_p1"].text
    assert _independent_run(lt_text, TARGET_ITEM, mutate_lt_to_le=True) != (
        oracle_part_one(lt_text)
    )
    assert _brute_force_count(
        lt_text, 1900, 2150, mutate_lt_to_le=True
    ) != oracle_part_two(lt_text)

    gt_text = by_id["t2_boundary_gt_eq_y_p1"].text
    assert _independent_run(gt_text, TARGET_ITEM, mutate_gt_to_ge=True) != (
        oracle_part_one(gt_text)
    )
    assert _brute_force_count(
        gt_text, 1900, 2150, mutate_gt_to_ge=True
    ) != oracle_part_two(gt_text)

    comb_text = by_id["t2_boundary_combined_chain_p1"].text
    assert _independent_run(comb_text, TARGET_ITEM, mutate_lt_to_le=True) != (
        oracle_part_one(comb_text)
    )
    assert _independent_run(comb_text, TARGET_ITEM, mutate_gt_to_ge=True) != (
        oracle_part_one(comb_text)
    )
    assert _brute_force_count(
        comb_text, 1900, 2150, mutate_lt_to_le=True
    ) != oracle_part_two(comb_text)
    assert _brute_force_count(
        comb_text, 1900, 2150, mutate_gt_to_ge=True
    ) != oracle_part_two(comb_text)

    # 4. unconditional_only has zero guards and exactly 1 Part 2 solution.
    uncond_p2 = [
        case
        for case in cases
        if case.category == "unconditional_only" and case.part == 2
    ]
    assert len(uncond_p2) >= 2
    for case in uncond_p2:
        program = parse_program(case.text)
        assert all(instr.cmp_op is None for instr in program)
        assert case.expected == "1"

    # 5. huge_constants contains 10**12+ operands/thresholds.
    huge_cases = [
        case for case in cases if case.category == "huge_constants" and case.part == 2
    ]
    assert len(huge_cases) >= 2
    for case in huge_cases:
        program = parse_program(case.text)
        assert any(abs(instr.value) >= 10**12 for instr in program)

    # 6. deep_interval_merging produces >= 2**32 solutions in O(1) intervals.
    deep_p2 = [
        case
        for case in cases
        if case.category == "deep_interval_merging" and case.part == 2
    ]
    assert len(deep_p2) >= 2
    for case in deep_p2:
        t0 = time.perf_counter()
        intervals = preimage_intervals(case.text)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert len(intervals) <= 10
        assert sum(hi - lo + 1 for lo, hi in intervals) >= 2**32
        assert elapsed_ms < 50.0
    assert by_id["t2_deep_merging_doubling_p2"].expected == str(2**45)
    assert by_id["t2_deep_merging_mixed_steps_p2"].expected == str(16 * 2**32)
    assert len(preimage_intervals(by_id["t2_deep_merging_mixed_steps_p2"].text)) == 1

    # 7. scaling_stress cases are Part 2 and oracle finishes in < 50 ms.
    stress_cases = [case for case in cases if case.category == "scaling_stress"]
    assert len(stress_cases) >= 3
    for case in stress_cases:
        assert case.part == 2
        t0 = time.perf_counter()
        count = oracle_part_two(case.text)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert str(count) == case.expected
        assert elapsed_ms < 50.0

    # High-fragmentation stress case reaches 32,769 disjoint intervals.
    frag_case = by_id["t2_scaling_stress_high_fragmentation_p2"]
    assert len(preimage_intervals(frag_case.text)) == 32769

    # Forward-splitting stress case stays at 2 backward intervals and answer 2.
    fwd_case = by_id["t2_scaling_stress_forward_splitting_p2"]
    assert fwd_case.expected == "2"
    fwd_intervals = preimage_intervals(fwd_case.text)
    assert len(fwd_intervals) == 2
    assert sum(hi - lo + 1 for lo, hi in fwd_intervals) == 2
    fwd_program = parse_program(fwd_case.text)
    for lo, hi in fwd_intervals:
        assert lo == hi
        assert execute_program(fwd_program, lo) == TARGET_ITEM


def test_parse_program_structure() -> None:
    """Verify parse_program parses all four instruction forms accurately."""
    text = (
        "acc = acc + 42\n"
        "acc = -7 - acc\n"
        "acc = acc + -3 if acc < 0\n"
        "acc = 100 - acc if acc > -50\n"
    )
    assert parse_program(text) == (
        Instruction(kind="add", value=42, cmp_op=None, threshold=None),
        Instruction(kind="sub", value=-7, cmp_op=None, threshold=None),
        Instruction(kind="add", value=-3, cmp_op="<", threshold=0),
        Instruction(kind="sub", value=100, cmp_op=">", threshold=-50),
    )


@pytest.mark.parametrize(
    "bad_input",
    [
        "",
        "   \n\n",
        "acc = acc - 5\n",
        "acc = 5 + acc\n",
        "acc = acc * 2\n",
        "acc = acc + 5 if acc <= 10\n",
        "acc = acc + 5 if acc >= 10\n",
        "acc = acc + 5 if acc == 10\n",
        "acc = acc + 5 if acc <\n",
        "acc = acc + abc\n",
        "acc = 10 - acc if x < 5\n",
        "x = x + 1\n",
        "acc = acc + 1 extra\n",
    ],
)
def test_oracles_reject_malformed_inputs(bad_input: str) -> None:
    """Both oracles raise ValueError on empty or malformed assembly inputs."""
    with pytest.raises(ValueError):
        oracle_part_one(bad_input)
    with pytest.raises(ValueError):
        oracle_part_two(bad_input)
