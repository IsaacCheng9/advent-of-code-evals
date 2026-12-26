"""Unit tests for the Day 1 (Dusty Shed) generality audit specification."""

from __future__ import annotations

import random
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generality.days import discover_days
from scripts.generality.days.day_01 import (
    EXAMPLE_INPUT,
    build_cases,
    get_spec,
    oracle_part_one,
    oracle_part_two,
)
from scripts.generality.runner import validate_day_spec


def _independent_sort_reference(text: str, *, most_common: bool) -> int:
    """Compute Day 1 answer using pure sorting and run-length grouping.

    Avoids collections.Counter and math.prod to provide an independent check
    of oracle_part_one and oracle_part_two.
    """
    nums = sorted(int(token) for token in text.split())
    assert nums, "Input must not be empty"

    groups: list[tuple[int, int]] = []
    current = nums[0]
    run_len = 1
    for value in nums[1:]:
        if value == current:
            run_len += 1
        else:
            groups.append((run_len, current))
            current = value
            run_len = 1
    groups.append((run_len, current))

    assert len(groups) >= 3
    if most_common:
        groups.sort(key=lambda pair: (-pair[0], pair[1]))
    else:
        groups.sort(key=lambda pair: (pair[0], pair[1]))

    if len(groups) > 3:
        assert groups[2][0] != groups[3][0]

    product = 1
    for _, item_id in groups[:3]:
        product *= item_id
    return product


def test_discover_days_loads_day_01() -> None:
    specs = discover_days()
    assert 1 in specs
    spec = specs[1]
    assert spec.day == 1
    assert spec.title == "Dusty Shed"
    assert spec.part_two_is_none is False


def test_validate_day_01_spec_passes_against_repo() -> None:
    spec = get_spec()
    cases = validate_day_spec(spec, REPO_ROOT)
    assert len(cases) > 0


def test_build_cases_deterministic_and_complete() -> None:
    first = build_cases()
    second = build_cases()
    assert first == second

    tier1 = [case for case in first if case.tier == "tier1"]
    tier2 = [case for case in first if case.tier == "tier2"]
    assert len(tier1) > 0
    assert len(tier2) > 0

    assert {case.part for case in tier1} == {1, 2}
    assert {case.part for case in tier2} == {1, 2}

    expected_tier1_categories = {"example", "baseline_random", "baseline_small"}
    expected_tier2_categories = {
        "exact_three_distinct",
        "small_distinct_overlap",
        "large_ids",
        "mixed_width_ids",
        "zero_id",
        "high_min_freq",
        "duplicate_heavy",
        "many_distinct",
        "whitespace_formatting",
        "clustered_order",
    }
    assert expected_tier1_categories.issubset({case.category for case in tier1})
    assert expected_tier2_categories.issubset({case.category for case in tier2})


def test_worked_example_answers() -> None:
    assert oracle_part_one(EXAMPLE_INPUT) == 186276
    assert oracle_part_two(EXAMPLE_INPUT) == 193050

    cases_by_id = {case.case_id: case for case in build_cases()}
    assert cases_by_id["t1_example_p1"].expected == "186276"
    assert cases_by_id["t1_example_p2"].expected == "193050"


def test_every_case_has_strictly_unique_frequency_cutoffs() -> None:
    for case in build_cases():
        ids = [int(line.strip()) for line in case.text.splitlines() if line.strip()]
        counts = Counter(ids)
        assert len(counts) >= 3, f"{case.case_id} has fewer than 3 distinct IDs"

        desc = sorted(counts.values(), reverse=True)
        asc = sorted(counts.values())
        if len(counts) > 3:
            assert desc[2] > desc[3], f"{case.case_id} ties at top-3 cutoff"
            assert asc[2] < asc[3], f"{case.case_id} ties at bottom-3 cutoff"


def test_oracles_match_independent_sort_reference_on_small_cases() -> None:
    small_cases = [
        case
        for case in build_cases()
        if case.category
        in {
            "example",
            "baseline_small",
            "exact_three_distinct",
            "small_distinct_overlap",
            "mixed_width_ids",
            "zero_id",
            "whitespace_formatting",
            "clustered_order",
        }
    ]
    assert len(small_cases) > 0
    for case in small_cases:
        if case.part == 1:
            expected = _independent_sort_reference(case.text, most_common=True)
            assert oracle_part_one(case.text) == expected
        else:
            expected = _independent_sort_reference(case.text, most_common=False)
            assert oracle_part_two(case.text) == expected

    # Cross-check on additional randomized small fixtures.
    rng = random.Random(990101)
    for trial in range(15):
        n_distinct = rng.randint(3, 12)
        ids = rng.sample(range(500), n_distinct)
        entries: list[int] = []
        if n_distinct == 3:
            freqs = [rng.randint(1, 5) for _ in range(3)]
        else:
            freqs = [10, 9, 8] + [1, 2, 2]
            if n_distinct < 6:
                freqs = [10, 7, 5, 2, 1][:n_distinct]
            else:
                freqs.extend(rng.randint(3, 7) for _ in range(n_distinct - 6))
        for item_id, count in zip(ids, freqs, strict=True):
            entries.extend([item_id] * count)
        rng.shuffle(entries)
        text = "\n".join(str(x) for x in entries) + "\n"
        assert oracle_part_one(text) == _independent_sort_reference(
            text, most_common=True
        ), f"Mismatch on trial {trial} Part 1"
        assert oracle_part_two(text) == _independent_sort_reference(
            text, most_common=False
        ), f"Mismatch on trial {trial} Part 2"


def test_oracles_reject_underdetermined_inputs() -> None:
    with pytest.raises(ValueError, match="at least 3 distinct IDs"):
        oracle_part_one("10\n10\n20\n")
    with pytest.raises(ValueError, match="at least 3 distinct IDs"):
        oracle_part_two("10\n20\n")

    # Top-3 boundary tie: counts 4, 3, 2, 2.
    tied_top = "1\n1\n1\n1\n2\n2\n2\n3\n3\n4\n4\n5\n"
    with pytest.raises(ValueError, match="Ambiguous top-3 frequency boundary"):
        oracle_part_one(tied_top)

    # Bottom-3 boundary tie: counts 1, 2, 3, 3, 5.
    tied_bottom = "1\n2\n2\n3\n3\n3\n4\n4\n4\n5\n5\n5\n5\n5\n"
    with pytest.raises(ValueError, match="Ambiguous bottom-3 frequency boundary"):
        oracle_part_two(tied_bottom)
