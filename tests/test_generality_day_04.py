"""Unit tests for the Advent of Code 2026 Day 4 generality audit spec."""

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
from scripts.generality.days.day_04 import (
    COLORS,
    PART1_EXAMPLE,
    PART2_EXAMPLE,
    build_cases,
    get_spec,
    oracle_part_one,
    oracle_part_two,
)
from scripts.generality.runner import validate_day_spec


def _bruteforce_min_period(barcode: str) -> int:
    """Find minimal period by constructing and verifying repeating templates.

    For each candidate period p from 1 to len(barcode), constructs an explicit
    length-p instruction template, repeats it to len(barcode), and checks
    character-by-character that every known position matches.

    Args:
        barcode: Non-empty barcode string of color letters and '?'.

    Returns:
        Smallest positive integer p whose repeated template reproduces all
        known characters in barcode.
    """
    length = len(barcode)
    for period in range(1, length + 1):
        template_chars: list[str] = []
        for offset in range(period):
            chosen = "r"
            for idx in range(offset, length, period):
                if barcode[idx] != "?":
                    chosen = barcode[idx]
                    break
            template_chars.append(chosen)
        template = "".join(template_chars)
        printed = (template * (length // period + 1))[:length]
        if all(
            target == "?" or out == target
            for out, target in zip(printed, barcode, strict=True)
        ):
            return period
    raise AssertionError("Unreachable: period == len(barcode) always matches")


def _exhaustive_small_alphabet_period(barcode: str, alphabet: str) -> int:
    """Find minimal period by trying every possible template over alphabet.

    Args:
        barcode: Short non-empty barcode using letters from alphabet and '?'.
        alphabet: Color characters allowed in candidate templates.

    Returns:
        Smallest period p for which some template in alphabet**p matches.
    """
    length = len(barcode)
    for period in range(1, length + 1):
        for chars in itertools.product(alphabet, repeat=period):
            template = "".join(chars)
            printed = (template * (length // period + 1))[:length]
            if all(
                target == "?" or out == target
                for out, target in zip(printed, barcode, strict=True)
            ):
                return period
    raise AssertionError("No matching template found for barcode")


def _adjacent_only_min_period(barcode: str) -> int:
    """Return the smallest period passing a buggy adjacent-only comparison.

    Only compares positions at distance p (i and i + p), missing conflicts
    bridged by '?' wildcards across multiple periods.

    Args:
        barcode: Non-empty barcode string of color letters and '?'.

    Returns:
        Smallest positive integer p with no adjacent-period conflict.
    """
    length = len(barcode)
    for period in range(1, length):
        if all(
            barcode[i] == "?"
            or barcode[i + period] == "?"
            or barcode[i] == barcode[i + period]
            for i in range(length - period)
        ):
            return period
    return length


def test_discover_days_loads_day_04() -> None:
    """Ensure discover_days() discovers and returns the Day 4 audit spec."""
    specs = discover_days()
    assert 4 in specs
    spec = specs[4]
    assert spec.day == 4
    assert spec.title == "Perilous Pier"
    assert spec.part_two_is_none is False
    assert spec.oracle_part_one is oracle_part_one
    assert spec.oracle_part_two is oracle_part_two
    assert spec.build_cases is build_cases


@pytest.mark.usefixtures("puzzle_input")
def test_validate_day_spec_passes() -> None:
    """Ensure validate_day_spec() passes against real input and results."""
    cases = validate_day_spec(get_spec(), REPO_ROOT)
    assert cases
    assert any(case.tier == "tier1" for case in cases)
    assert any(case.tier == "tier2" for case in cases)


def test_build_cases_deterministic_and_complete() -> None:
    """Verify determinism, worked examples, and category coverage."""
    first = build_cases()
    second = build_cases()
    assert first == second

    by_id = {case.case_id: case for case in first}
    assert len(by_id) == len(first)

    # Both worked examples from problem.txt must be in Tier 1.
    p1_ex = by_id["t1_p1_example"]
    assert p1_ex.tier == "tier1"
    assert p1_ex.part == 1
    assert p1_ex.expected == "16"
    assert p1_ex.text.strip() == PART1_EXAMPLE

    p2_ex = by_id["t1_p2_example"]
    assert p2_ex.tier == "tier1"
    assert p2_ex.part == 2
    assert p2_ex.expected == "16"
    assert p2_ex.text.strip() == PART2_EXAMPLE

    tier1_categories = {case.category for case in first if case.tier == "tier1"}
    assert {"worked_example", "random_input_shape"} <= tier1_categories

    tier2_categories = {case.category for case in first if case.tier == "tier2"}
    expected_tier2 = {
        "all_wildcards",
        "single_char",
        "constant_color",
        "no_wildcards",
        "full_length_period",
        "non_dividing_period",
        "period_past_half",
        "whitespace_splitting",
        "wildcard_bridged_conflict",
        "all_six_colors",
    }
    assert expected_tier2 <= tier2_categories

    # Both parts must be covered in both tiers.
    for tier in ("tier1", "tier2"):
        parts = {case.part for case in first if case.tier == tier}
        assert parts == {1, 2}


def test_tier2_stress_case_invariants() -> None:
    """Verify Tier 2 stress cases satisfy their targeted edge properties."""
    cases = build_cases()

    for case in cases:
        if case.tier != "tier2":
            continue
        lines = [line.strip() for line in case.text.splitlines() if line.strip()]
        joined = "".join(case.text.split())

        if case.category == "all_wildcards":
            assert set(joined) == {"?"}
            expected_ans = len(lines) if case.part == 1 else 1
            assert case.expected == str(expected_ans)
        elif case.category == "single_char":
            if case.part == 1:
                assert all(len(line) == 1 for line in lines)
            else:
                assert len(joined) == 1
                assert case.expected == "1"
        elif case.category == "constant_color":
            if case.part == 1:
                for line in lines:
                    assert len({ch for ch in line if ch != "?"}) == 1
                    assert oracle_part_one(line) == 1
                assert case.expected == str(len(lines))
            else:
                assert len({ch for ch in joined if ch != "?"}) == 1
                assert case.expected == "1"
        elif case.category == "no_wildcards":
            assert "?" not in joined
        elif case.category == "full_length_period":
            if case.part == 1:
                for line in lines:
                    assert oracle_part_one(line) == len(line)
            else:
                assert case.expected == str(len(joined))
        elif case.category == "non_dividing_period":
            if case.part == 1:
                for line in lines:
                    period = oracle_part_one(line)
                    assert len(line) % period != 0
            else:
                period = int(case.expected or "0")
                assert len(joined) % period != 0
        elif case.category == "period_past_half":
            if case.part == 1:
                for line in lines:
                    assert oracle_part_one(line) > len(line) // 2
            else:
                assert int(case.expected or "0") > len(joined) // 2
        elif case.category == "wildcard_bridged_conflict":
            if case.part == 1:
                for line in lines:
                    assert _adjacent_only_min_period(line) != oracle_part_one(line)
                buggy_sum = sum(_adjacent_only_min_period(line) for line in lines)
                assert str(buggy_sum) != case.expected
            else:
                assert str(_adjacent_only_min_period(joined)) != case.expected
        elif case.category == "all_six_colors":
            assert set(COLORS) <= set(joined)

    # Newline-splitting cases must include blank lines.
    ws_cases = [c for c in cases if c.category == "whitespace_splitting"]
    assert any("\n\n" in c.text for c in ws_cases)

    # Every generated test case must use only the spec alphabet and newlines.
    allowed_chars = {"r", "o", "y", "g", "b", "v", "?", "\n"}
    for case in cases:
        assert set(case.text) <= allowed_chars, case.case_id


def test_oracle_matches_bruteforce_template_verifier() -> None:
    """Compare oracle with explicit template replay on small barcodes."""
    rng = random.Random(4042026)
    explicit_barcodes = [
        "r",
        "?",
        "???",
        "r?o",
        "r?????o",
        "rrrrrrro",
        "ooo???rrr",
        "rgbrgbrgbr",
        "?rv",
        "o??v???y",
        "??bg?v??",
        "??b?????",
        "roygbvroygbv",
        "r" + "?" * 11 + "o",
        "o" + "r" * 11 + "????",
    ]
    for barcode in explicit_barcodes:
        expected = _bruteforce_min_period(barcode)
        assert oracle_part_one(barcode) == expected
        assert oracle_part_two(barcode) == expected

    # Cross-check on 120 seeded random small barcodes (lengths 1..20).
    symbols = COLORS + "????"
    random_lines: list[str] = []
    for _ in range(120):
        length = rng.randint(1, 20)
        barcode = "".join(rng.choice(symbols) for _ in range(length))
        random_lines.append(barcode)
        expected = _bruteforce_min_period(barcode)
        assert oracle_part_one(barcode) == expected
        assert oracle_part_two(barcode) == expected

    # Multi-line Part 1 sum and whitespace-split Part 2 must also match.
    multi = "\n".join(random_lines[:20]) + "\n"
    assert oracle_part_one(multi) == sum(
        _bruteforce_min_period(line) for line in random_lines[:20]
    )
    spaced = "  \n\n ".join(random_lines[:6]) + "\n"
    assert oracle_part_two(spaced) == _bruteforce_min_period("".join(random_lines[:6]))


def test_oracle_matches_exhaustive_template_search() -> None:
    """Cross-check oracle exhaustively over a 3-color alphabet."""
    alphabet = "roy"
    rng = random.Random(9904)
    # Test all 4^3 = 64 length-3 barcodes plus sampled length-4 and length-5.
    for chars in itertools.product(alphabet + "?", repeat=3):
        barcode = "".join(chars)
        assert oracle_part_one(barcode) == _exhaustive_small_alphabet_period(
            barcode, alphabet
        )

    for length in (4, 5):
        for _ in range(40):
            barcode = "".join(rng.choice(alphabet + "?") for _ in range(length))
            assert oracle_part_one(barcode) == _exhaustive_small_alphabet_period(
                barcode, alphabet
            )


def test_oracle_part_two_rejects_empty_input() -> None:
    """Verify oracle_part_two raises ValueError on whitespace-only input."""
    with pytest.raises(ValueError, match="empty"):
        oracle_part_two("   \n\t\n  ")
