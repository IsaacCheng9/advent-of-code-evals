"""Unit tests for the Day 8 (Word Pass) generality audit spec."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generality.days import discover_days
from scripts.generality.days.day_08 import (
    PART_TWO_OFFSET,
    _deep_chain_pos,
    build_cases,
    char_at,
    get_spec,
    oracle_part_one,
    oracle_part_two,
)
from scripts.generality.runner import validate_day_spec


def _brute_force_extend(seed: str, target_len: int) -> str:
    """Build the extended Day 8 string explicitly up to at least target_len."""
    chars = list(seed)
    step = 1
    while len(chars) < target_len:
        if 2 * step - 1 > len(chars):
            raise ValueError(
                f"Step {step} requires length {2 * step - 1}, got {len(chars)}"
            )
        chars.extend(reversed(chars[step - 1 : 2 * step - 1]))
        step += 1
    return "".join(chars)


def _count_backtrack_hops(seed_len: int, pos_0based: int) -> int:
    """Count exact backtracking steps from pos_0based back into the seed."""
    pos = pos_0based
    hops = 0
    while pos >= seed_len:
        dist = pos - seed_len
        step = (math.isqrt(8 * dist + 1) + 1) // 2
        offset = dist - step * (step - 1) // 2
        pos = 2 * step - 2 - offset
        hops += 1
    return hops


def test_discover_days_loads_day_08() -> None:
    """Verify discover_days() loads Day 8 with expected metadata."""
    specs = discover_days()
    assert 8 in specs
    spec = specs[8]
    assert spec.day == 8
    assert spec.title == "Word Pass"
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

    worked = {
        case.part: (case.text, case.expected)
        for case in cases
        if case.tier == "tier1" and case.category == "worked_example"
    }
    expected_example = "Seed: abcde\nPassword start: 60\nPassword length: 8\n"
    assert worked == {
        1: (expected_example, "dceacbed"),
        2: (expected_example, "edebcaac"),
    }

    tier1_categories = {case.category for case in cases if case.tier == "tier1"}
    assert tier1_categories >= {"worked_example", "standard_seeded"}

    tier2_categories = {case.category for case in cases if case.tier == "tier2"}
    assert tier2_categories >= {
        "start_at_one",
        "seed_boundary_span",
        "block_boundary_span",
        "length_exceeds_seed",
        "single_char_boundary",
        "extreme_seed_length",
        "huge_start",
        "deep_reversal_chain",
    }

    # Verify extreme seed lengths include 1, 2, and 26.
    seed_lengths = set()
    huge_starts: list[int] = []
    for case in cases:
        lines = dict(line.split(": ", 1) for line in case.text.strip().splitlines())
        seed_lengths.add(len(lines["Seed"]))
        if case.category == "huge_start":
            huge_starts.append(int(lines["Password start"]))
    assert {1, 2, 26} <= seed_lengths
    assert any(start > 2**53 for start in huge_starts)
    assert any(start > 2**64 for start in huge_starts)


@pytest.mark.parametrize(
    "seed",
    [
        "ab",
        "abcde",
        "swbchgpd",
    ],
)
def test_oracle_matches_brute_force_every_position_to_5000(seed: str) -> None:
    """Verify char_at matches brute-force expansion at every index 1..5000."""
    extended = _brute_force_extend(seed, 5000)
    reconstructed = "".join(char_at(seed, pos) for pos in range(5000))
    assert reconstructed == extended[:5000]


def test_length_one_seed_bounds() -> None:
    """Verify length-1 seeds succeed on 0-based indices 0..1 and reject >= 2."""
    assert char_at("a", 0) == "a"
    assert char_at("a", 1) == "a"
    assert _brute_force_extend("a", 2) == "aa"
    with pytest.raises(ValueError):
        char_at("a", 2)
    with pytest.raises(ValueError):
        _brute_force_extend("a", 3)
    with pytest.raises(ValueError):
        oracle_part_one("Seed: a\nPassword start: 3\nPassword length: 1\n")
    with pytest.raises(ValueError):
        oracle_part_two("Seed: a\nPassword start: 1\nPassword length: 1\n")


@pytest.mark.parametrize(
    "seed",
    [
        "xy",
        "abcde",
        "swbchgpd",
        "abcdefghijklmnopqrstuvwxyz",
    ],
)
def test_oracle_matches_brute_force_to_20000(seed: str) -> None:
    """Cross-verify exact oracle against brute-force construction to 20,000."""
    extended = _brute_force_extend(seed, 20_000)
    reconstructed = "".join(char_at(seed, pos) for pos in range(20_000))
    assert reconstructed == extended[:20_000]

    # Also verify oracle_part_one slices across boundary positions.
    for start, length in (
        (1, len(seed)),
        (1, 25),
        (len(seed), 15),
        (19_950, 50),
    ):
        text = f"Seed: {seed}\nPassword start: {start}\nPassword length: {length}\n"
        assert oracle_part_one(text) == extended[start - 1 : start - 1 + length]


def test_deep_chain_pos_exact_hop_counts() -> None:
    """Verify _deep_chain_pos produces exact requested hop depths."""
    for seed_len, hops in ((2, 9), (2, 11), (8, 7), (5, 8)):
        pos = _deep_chain_pos(seed_len, hops, target_index=0)
        assert _count_backtrack_hops(seed_len, pos) == hops
        assert char_at("a" + "b" * (seed_len - 1), pos) == "a"


def test_part_two_matches_part_one_with_offset() -> None:
    """Verify oracle_part_two equals oracle_part_one shifted by offset."""
    seed = "swbchgpd"
    start = 1267
    length = 16
    p2_text = f"Seed: {seed}\nPassword start: {start}\nPassword length: {length}\n"
    shifted_p1_text = (
        f"Seed: {seed}\n"
        f"Password start: {start + PART_TWO_OFFSET}\n"
        f"Password length: {length}\n"
    )
    assert oracle_part_two(p2_text) == oracle_part_one(shifted_p1_text)


def test_oracle_rejects_invalid_inputs() -> None:
    """Verify oracles and char_at reject malformed or out-of-range inputs."""
    bad_inputs = (
        "",
        "Seed: abcde\nPassword start: 10\n",
        "Seed: \nPassword start: 10\nPassword length: 5\n",
        "Seed: abc12\nPassword start: 10\nPassword length: 5\n",
        "Seed: abcde\nPassword start: 0\nPassword length: 5\n",
        "Seed: abcde\nPassword start: 10\nPassword length: 0\n",
        "Malformed line without colon\n",
    )
    for bad in bad_inputs:
        with pytest.raises(ValueError):
            oracle_part_one(bad)
        with pytest.raises(ValueError):
            oracle_part_two(bad)

    with pytest.raises(ValueError):
        char_at("", 0)
    with pytest.raises(ValueError):
        char_at("abc", -1)
