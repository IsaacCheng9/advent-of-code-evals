"""Unit tests for the Day 2 (Fulminating Farmland) generality audit spec."""

from __future__ import annotations

import itertools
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
from scripts.generality.days.day_02 import (
    COLORS,
    build_cases,
    get_spec,
    oracle_part_one,
    oracle_part_two,
)
from scripts.generality.runner import validate_day_spec


def _explicit_track_part_one(program: str) -> int:
    """Compute Part 1 distance by searching along an explicit track."""
    clean = program.strip()
    track = COLORS * (len(clean) + 2)
    idx = 0
    for color in clean:
        idx = track.index(color, idx + 1)
    return idx


def _explicit_track_greedy_part_two(program: str) -> int:
    """Compute Part 2 distance by greedily picking the furthest next index."""
    clean = program.strip()
    track = COLORS * (len(clean) + 2)
    counts = Counter(clean)
    idx = 0
    for _ in range(len(clean)):
        best_color = max(
            (color for color, count in counts.items() if count > 0),
            key=lambda color: track.index(color, idx + 1) - idx,
        )
        idx = track.index(best_color, idx + 1)
        counts[best_color] -= 1
    return idx


def _closed_form_part_two(program: str) -> int:
    """Compute the closed-form verification value for Part 2 distance."""
    clean = program.strip()
    n = len(clean)
    nonzero_indices = [COLORS.index(c) for c in clean if c != "r"]
    if not nonzero_indices:
        return 6 * n
    return 6 * (n - 1) + min(nonzero_indices)


def test_discover_days_loads_day_02() -> None:
    """Verify discover_days() loads Day 2 with expected metadata."""
    specs = discover_days()
    assert 2 in specs
    spec = specs[2]
    assert spec.day == 2
    assert spec.title == "Fulminating Farmland"
    assert spec.part_two_is_none is False
    assert spec == get_spec()


@pytest.mark.usefixtures("puzzle_input")
def test_validate_day_spec_passes() -> None:
    """Verify validate_day_spec() passes against real input and results."""
    spec = get_spec()
    validated_cases = validate_day_spec(spec, REPO_ROOT)
    assert validated_cases == build_cases()
    assert len(validated_cases) > 0


def test_build_cases_is_deterministic() -> None:
    """Verify build_cases() returns identical results across repeated calls."""
    first = build_cases()
    second = build_cases()
    assert first == second
    assert len({case.case_id for case in first}) == len(first)
    assert {case.tier for case in first} == {"tier1", "tier2"}
    assert {case.part for case in first} == {1, 2}


def test_build_cases_covers_worked_examples_and_categories() -> None:
    """Verify build_cases() covers worked examples and Tier 1/2 categories."""
    cases = build_cases()

    tier1_examples = {
        (case.part, case.text.strip()): case.expected
        for case in cases
        if case.tier == "tier1" and case.category == "worked_example"
    }
    assert tier1_examples == {
        (1, "obbvb"): "16",
        (1, "roygbv"): "11",
        (1, "vbgyor"): "30",
        (1, "vvvvvv"): "35",
        (2, "rybryb"): "32",
        (2, "vrvbvg"): "33",
        (2, "groovyyoyo"): "55",
        (2, "roygbvroygbvroygbv"): "103",
    }

    tier1_categories = {case.category for case in cases if case.tier == "tier1"}
    assert tier1_categories >= {
        "worked_example",
        "random_six_color",
        "random_input_shape",
    }

    tier2_categories = {case.category for case in cases if case.tier == "tier2"}
    assert tier2_categories >= {
        "single_char",
        "single_color_repeat",
        "missing_colors",
        "starts_with_red",
        "adjacent_repeats",
        "frequency_balance",
        "whitespace",
        "all_transitions",
        "large_scale",
    }

    single_chars = {
        (case.part, case.text.strip())
        for case in cases
        if case.category == "single_char"
    }
    assert single_chars == {(part, color) for part in (1, 2) for color in COLORS}

    missing_cardinalities = {
        len(set(case.text.strip()))
        for case in cases
        if case.category == "missing_colors"
    }
    assert missing_cardinalities == {2, 3, 4}

    whitespace_texts = {case.text for case in cases if case.category == "whitespace"}
    assert any(not text.endswith("\n") for text in whitespace_texts)
    assert any(text.endswith("   \n") for text in whitespace_texts)
    assert any(text.endswith("\n\n\n") for text in whitespace_texts)
    assert any(text.endswith("\r\n") for text in whitespace_texts)

    transition_cases = [
        case for case in cases if case.category == "all_transitions" and case.part == 1
    ]
    assert len(transition_cases) == 1
    program = transition_cases[0].text.strip()
    assert len(program) == 36
    seen_pairs: set[tuple[str, str]] = set()
    prev = "r"
    for ch in program:
        seen_pairs.add((prev, ch))
        prev = ch
    assert len(seen_pairs) == 36


def test_oracle_part_one_matches_explicit_track_simulation() -> None:
    """Verify oracle_part_one matches explicit-track simulation on inputs."""
    for length in range(1, 5):
        for tup in itertools.product(COLORS, repeat=length):
            program = "".join(tup)
            assert oracle_part_one(program) == _explicit_track_part_one(program)

    rng = random.Random(12345)
    for _ in range(100):
        length = rng.randint(1, 80)
        program = "".join(rng.choice(COLORS) for _ in range(length))
        assert oracle_part_one(f"{program}  \r\n") == _explicit_track_part_one(program)


def test_oracle_part_two_matches_brute_force_permutations() -> None:
    """Verify oracle_part_two matches brute-force max and track greedy."""
    # Exhaustive check over every multiset of length 1..5 (461 multisets).
    for length in range(1, 6):
        for multiset in itertools.combinations_with_replacement(COLORS, length):
            program = "".join(multiset)
            oracle_val = oracle_part_two(program)
            greedy_val = _explicit_track_greedy_part_two(program)
            brute_max = max(
                _explicit_track_part_one("".join(perm))
                for perm in set(itertools.permutations(multiset))
            )
            assert oracle_val == greedy_val
            assert oracle_val == brute_max

    # Targeted length-6 multisets including problem examples and single-color.
    for program in ("rybryb", "vrvbvg", "rrrrrr", "bbbbbb", "roygbv", "ovvvvb"):
        oracle_val = oracle_part_two(program)
        brute_max = max(
            _explicit_track_part_one("".join(perm))
            for perm in set(itertools.permutations(program))
        )
        assert oracle_val == _explicit_track_greedy_part_two(program)
        assert oracle_val == brute_max


def test_oracle_part_two_matches_closed_form_theorem() -> None:
    """Verify oracle_part_two matches the closed-form theorem on inputs."""
    for case in build_cases():
        if case.part == 2:
            expected = _closed_form_part_two(case.text)
            assert oracle_part_two(case.text) == expected

    rng = random.Random(67890)
    for _ in range(200):
        subset_size = rng.randint(1, len(COLORS))
        palette = "".join(rng.sample(COLORS, subset_size))
        length = rng.randint(1, 150)
        program = "".join(rng.choice(palette) for _ in range(length))
        assert oracle_part_two(program) == _closed_form_part_two(program)


def test_oracle_rejects_empty_and_invalid_inputs() -> None:
    """Verify both oracles reject empty and invalid program inputs."""
    for bad_input in ("", "   \n", "x\n", "roygbvz\n", "ROYGBV\n"):
        with pytest.raises(ValueError):
            oracle_part_one(bad_input)
        with pytest.raises(ValueError):
            oracle_part_two(bad_input)
