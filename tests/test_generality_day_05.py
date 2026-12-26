"""Unit tests for the Advent of Code 2026 Day 5 generality audit spec."""

from __future__ import annotations

import itertools
import random
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generality.days import discover_days
from scripts.generality.days.day_05 import (
    build_cases,
    get_spec,
    oracle_part_one,
    oracle_part_two,
)
from scripts.generality.runner import validate_day_spec


def _ref_press(display: int, token: str, cap: int | None) -> int:
    """Apply a raw bracketed button token using independent string logic.

    Args:
        display: Current non-negative display integer.
        token: Raw bracketed button string such as '[9]' or '[1->9]'.
        cap: Optional inclusive upper bound on displayable integers.

    Returns:
        Updated integer shown on the microwave screen.
    """
    body = token[1:-1]
    if body == "oct":
        candidate = int(oct(display)[2:])
    elif body == "bksp":
        text = str(display)
        candidate = 0 if len(text) <= 1 else int(text[:-1])
    elif body.startswith("*"):
        candidate = display * int(body[1:])
    elif body.startswith("/"):
        candidate = display // int(body[1:])
    elif "->" in body:
        old, new = body.split("->", maxsplit=1)
        candidate = int(str(display).replace(old, new))
    else:
        candidate = int(body) if display == 0 else int(f"{display}{body}")

    if cap is not None and candidate > cap:
        return display
    return candidate


def _ref_part_one_reachable(text: str) -> set[int]:
    """Enumerate all values reachable in <= 3 presses via brute-force tuples.

    Args:
        text: Space-separated button tokens.

    Returns:
        Set of all distinct integers reachable from 0 in 0..3 button presses.
    """
    tokens = text.split()
    reachable: set[int] = {0}
    for length in range(1, 4):
        for seq in itertools.product(tokens, repeat=length):
            val = 0
            for token in seq:
                val = _ref_press(val, token, cap=None)
            reachable.add(val)
    return reachable


def _ref_part_two_reachable(text: str) -> set[int]:
    """Compute all values reachable in 0..9999 via fixed-point set closure.

    Args:
        text: Space-separated button tokens.

    Returns:
        Set of all distinct integers in 0..9999 reachable from 0.
    """
    tokens = text.split()
    reachable: set[int] = {0}
    while True:
        added: set[int] = set()
        for val in reachable:
            for token in tokens:
                nxt = _ref_press(val, token, cap=9999)
                if nxt not in reachable:
                    added.add(nxt)
        if not added:
            return reachable
        reachable.update(added)


def test_discover_days_loads_day_05() -> None:
    """discover_days() discovers and loads the Day 5 audit specification."""
    specs = discover_days()
    assert 5 in specs
    spec = specs[5]
    assert spec.day == 5
    assert spec.title == "Rhythmic Factory"
    assert spec.part_two_is_none is False


def test_validate_day_spec_passes() -> None:
    """Verify validate_day_spec() on Day 5 cases and the real input."""
    spec = get_spec()
    cases = validate_day_spec(spec, REPO_ROOT)
    assert len(cases) > 0
    raw_input = (REPO_ROOT / "2026" / "day_05" / "input.txt").read_text(
        encoding="utf-8"
    )
    assert oracle_part_one(raw_input) == 25282
    assert oracle_part_two(raw_input) == 43083850


def test_build_cases_deterministic_and_complete() -> None:
    """build_cases() is deterministic and covers Tier 1 and Tier 2 suites."""
    cases_first = build_cases()
    cases_second = build_cases()
    assert cases_first == cases_second

    by_id = {case.case_id: case for case in cases_first}
    assert len(by_id) == len(cases_first)

    tier1_cases = [case for case in cases_first if case.tier == "tier1"]
    tier2_cases = [case for case in cases_first if case.tier == "tier2"]
    assert len(tier1_cases) >= 8
    assert len(tier2_cases) >= 34

    # Worked example from problem.txt must match verified prose answers.
    assert by_id["t1_example_worked_p1"].expected == "4268"
    assert by_id["t1_example_worked_p2"].expected == "35332647"

    tier1_categories = {case.category for case in tier1_cases}
    assert {"worked_example", "baseline_input_shape"} <= tier1_categories

    tier2_categories = {case.category for case in tier2_cases}
    expected_tier2 = {
        "multi_digit_append",
        "zero_append",
        "div_by_one",
        "multi_digit_replace",
        "duplicate_buttons",
        "cap_boundary_9999",
        "minimal_single_button",
        "oct_boundary",
        "non_divisible_truncation",
        "multi_digit_mul",
        "mul_by_zero",
        "large_operands",
        "full_state_space",
    }
    assert expected_tier2 <= tier2_categories


def test_tier2_stress_invariants() -> None:
    """Explicitly verify every Tier 2 stress invariant on generated cases."""
    by_id = {case.case_id: case for case in build_cases()}

    # Multi-digit append: [12], [99], [9999].
    append_12_text = by_id["t2_multi_digit_append_12_p2"].text
    assert "[12]" in append_12_text.split()
    assert 121212 in _ref_part_one_reachable(append_12_text)
    p2_append_12 = _ref_part_two_reachable(append_12_text)
    assert 1212 in p2_append_12
    assert max(p2_append_12) <= 9999

    append_99_text = by_id["t2_multi_digit_append_99_p2"].text
    assert "[99]" in append_99_text.split()
    p2_append_99 = _ref_part_two_reachable(append_99_text)
    assert 9999 in p2_append_99
    assert max(p2_append_99) == 9999

    append_9999_text = by_id["t2_multi_digit_append_9999_p2"].text
    assert "[9999]" in append_9999_text.split()
    assert 9999 in _ref_part_two_reachable(append_9999_text)

    # Zero append: [0] stays at 0; [3] [0] hits 3000 and blocks 30000.
    assert by_id["t2_single_zero_append_p1"].expected == "0"
    assert by_id["t2_single_zero_append_p2"].expected == "0"
    zero_append_text = by_id["t2_zero_append_p2"].text
    assert "[0]" in zero_append_text.split()
    p2_zero = _ref_part_two_reachable(zero_append_text)
    assert {0, 3, 30, 300, 3000} <= p2_zero
    assert 30000 not in p2_zero

    # [/1] identity divisor leaves reachability identical to omitting [/1].
    div1_text = by_id["t2_div_by_one_p2"].text
    assert "[/1]" in div1_text.split()
    without_div1 = " ".join(tok for tok in div1_text.split() if tok != "[/1]")
    assert oracle_part_one(div1_text) == oracle_part_one(without_div1)
    assert oracle_part_two(div1_text) == oracle_part_two(without_div1)

    # Multi-digit replacements: [12->3], [0->99], [1->10], [1->0], [12->345].
    rep_12_3_text = by_id["t2_replace_12_to_3_p2"].text
    assert "[12->3]" in rep_12_3_text.split()
    without_rep_12_3 = " ".join(
        tok for tok in rep_12_3_text.split() if tok != "[12->3]"
    )
    assert oracle_part_two(rep_12_3_text) != oracle_part_two(without_rep_12_3)

    rep_0_99_text = by_id["t2_replace_0_to_99_p2"].text
    assert "[0->99]" in rep_0_99_text.split()
    p2_rep_0_99 = _ref_part_two_reachable(rep_0_99_text)
    assert {0, 99, 990, 9999} <= p2_rep_0_99
    assert 19999 not in p2_rep_0_99

    rep_1_10_text = by_id["t2_replace_1_to_10_p2"].text
    assert "[1->10]" in rep_1_10_text.split()
    p2_rep_1_10 = _ref_part_two_reachable(rep_1_10_text)
    assert {1, 10, 100, 1000, 1010} <= p2_rep_1_10
    assert 101010 not in p2_rep_1_10

    rep_zero_text = by_id["t2_replace_leading_zero_p2"].text
    assert "[1->0]" in rep_zero_text.split()
    without_rep_zero = " ".join(tok for tok in rep_zero_text.split() if tok != "[1->0]")
    assert 2 in _ref_part_one_reachable(rep_zero_text)
    assert 2 in _ref_part_two_reachable(rep_zero_text)
    assert 2 not in _ref_part_one_reachable(without_rep_zero)
    assert 2 not in _ref_part_two_reachable(without_rep_zero)

    rep_12_345_text = by_id["t2_replace_12_to_345_p2"].text
    assert "[12->345]" in rep_12_345_text.split()
    assert 345 in _ref_part_two_reachable(rep_12_345_text)

    # Duplicate buttons match the worked example identically.
    dup_tokens = by_id["t2_duplicate_buttons_p1"].text.split()
    assert len(dup_tokens) > len(set(dup_tokens))
    assert by_id["t2_duplicate_buttons_p1"].expected == "4268"
    assert by_id["t2_duplicate_buttons_p2"].expected == "35332647"

    # 9999 cap boundary: 9999 reachable, 10000 blocked in Part 2.
    for cid in ("t2_cap_boundary_9999_p2", "t2_cap_boundary_mul_9999_p2"):
        p2_cap = _ref_part_two_reachable(by_id[cid].text)
        assert 9999 in p2_cap
        assert 10000 not in p2_cap
        assert max(p2_cap) == 9999

    # Minimal single-button sets have exactly 1 token and closed-form sums.
    for cid, expected in (
        ("t2_single_bksp_p1", "0"),
        ("t2_single_bksp_p2", "0"),
        ("t2_single_append_7_p1", "861"),
        ("t2_single_append_7_p2", "8638"),
        ("t2_single_oct_p1", "0"),
        ("t2_single_oct_p2", "0"),
    ):
        assert len(by_id[cid].text.split()) == 1
        assert by_id[cid].expected == expected

    # Octal boundaries: 512->1000 and 4095->7777 valid; 4096->10000 blocked.
    p2_oct_pow2 = _ref_part_two_reachable(by_id["t2_oct_powers_of_two_p2"].text)
    assert {512, 1000, 4096} <= p2_oct_pow2
    assert 10000 not in p2_oct_pow2

    p2_oct_thresh = _ref_part_two_reachable(by_id["t2_oct_4095_vs_4096_p2"].text)
    assert {4095, 7777, 4096} <= p2_oct_thresh
    assert 10000 not in p2_oct_thresh

    # Non-divisible floor division: 118 // 7 = 16, 16 // 7 = 2.
    p2_trunc = _ref_part_two_reachable(by_id["t2_non_divisible_truncation_p2"].text)
    assert {118, 16, 2} <= p2_trunc

    # Multi-digit multiplier [*11] reaches 123 -> 1353.
    p2_mul11 = _ref_part_two_reachable(by_id["t2_multi_digit_mul_11_p2"].text)
    assert {123, 1353} <= p2_mul11

    # [*0] leaves reachability unchanged because 0 is always reachable.
    mul0_text = by_id["t2_mul_by_zero_p2"].text
    assert "[*0]" in mul0_text.split()
    without_mul0 = " ".join(tok for tok in mul0_text.split() if tok != "[*0]")
    assert oracle_part_one(mul0_text) == oracle_part_one(without_mul0)
    assert oracle_part_two(mul0_text) == oracle_part_two(without_mul0)

    # Large operands: Part 1 exceeds 9999 while Part 2 stays capped at 9999.
    large_oct_text = by_id["t2_large_operands_oct_replace_p1"].text
    assert {12300, 30014} <= _ref_part_one_reachable(large_oct_text)
    assert max(_ref_part_two_reachable(large_oct_text)) <= 9999

    over_cap_text = by_id["t2_operands_over_cap_p1"].text
    assert 70000 in _ref_part_one_reachable(over_cap_text)
    assert 70000 not in _ref_part_two_reachable(over_cap_text)

    # Full state-space closed forms: sum(0..999) and sum(0..9999).
    assert by_id["t2_all_digits_dense_p1"].expected == "499500"
    assert by_id["t2_all_digits_dense_p2"].expected == "49995000"


def test_oracles_match_independent_reference_on_small_sets() -> None:
    """Cross-verify both oracles against brute-force / closure references."""
    handcrafted = [
        "[9] [*9] [/2] [1->9] [oct] [bksp]",
        "[bksp]",
        "[oct]",
        "[0]",
        "[7]",
        "[12] [/2] [bksp]",
        "[99] [*2]",
        "[1] [2] [12->3] [1->0]",
        "[0->99] [0] [/5]",
        "[1] [1->10] [bksp]",
        "[1] [*2] [oct]",
        "[1] [8] [/7] [/3]",
        "[7] [/1] [*0] [*1]",
        "[123] [*100] [1->9] [oct]",
        "[7] [7] [*3] [*3] [bksp] [bksp]",
    ]

    # Add deterministic seeded small random button sets.
    rng = random.Random(20260599)
    pool = [
        "[0]",
        "[1]",
        "[3]",
        "[7]",
        "[12]",
        "[*0]",
        "[*2]",
        "[*11]",
        "[/1]",
        "[/3]",
        "[/7]",
        "[0->5]",
        "[1->0]",
        "[1->10]",
        "[12->3]",
        "[oct]",
        "[bksp]",
    ]
    random_sets = [" ".join(rng.sample(pool, 4)) for _ in range(10)]

    for text in handcrafted + random_sets:
        assert oracle_part_one(text) == sum(_ref_part_one_reachable(text))
        assert oracle_part_two(text) == sum(_ref_part_two_reachable(text))


def test_all_build_cases_match_independent_reference() -> None:
    """Verify every generated case matches the independent reference."""
    for case in build_cases():
        ref = _ref_part_one_reachable if case.part == 1 else _ref_part_two_reachable
        assert case.expected == str(sum(ref(case.text)))


@pytest.mark.parametrize(
    "bad_input",
    [
        "",
        "   \n",
        "9",
        "[]",
        "[foo]",
        "[*]",
        "[*abc]",
        "[/0]",
        "[/]",
        "[1->]",
        "[->2]",
        "[1->2->3]",
        "[-1]",
    ],
)
def test_oracles_reject_malformed_inputs(bad_input: str) -> None:
    """Both oracles raise ValueError on empty or malformed button inputs."""
    with pytest.raises(ValueError):
        oracle_part_one(bad_input)
    with pytest.raises(ValueError):
        oracle_part_two(bad_input)
