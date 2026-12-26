"""Unit tests for the Advent of Code 2026 Day 3 generality audit spec."""

from __future__ import annotations

import itertools
import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generality.days import discover_days
from scripts.generality.days.day_03 import (
    build_cases,
    get_spec,
    oracle_part_one,
    oracle_part_two,
)
from scripts.generality.runner import validate_day_spec


def _brute_force_counts(text: str) -> tuple[int, int]:
    """Count axis-aligned and all-orientation squares via O(T^4) 4-tuples.

    Four integer points form a square if and only if their six pairwise
    squared distances sort to [s, s, s, s, 2*s, 2*s] with s > 0. The square
    is axis-aligned if and only if its vertices span exactly two distinct rows
    and two distinct columns.

    Args:
        text: Raw forest map text.

    Returns:
        Tuple of (axis_aligned_count, all_orientations_count).
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    trees = [
        (r, c) for r, line in enumerate(lines) for c, ch in enumerate(line) if ch == "#"
    ]
    axis_aligned = 0
    all_squares = 0
    for quad in itertools.combinations(trees, 4):
        dists = sorted(
            (p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2
            for p1, p2 in itertools.combinations(quad, 2)
        )
        side_sq = dists[0]
        if (
            side_sq > 0
            and dists[0] == dists[1] == dists[2] == dists[3]
            and dists[4] == dists[5] == 2 * side_sq
        ):
            all_squares += 1
            if len({pt[0] for pt in quad}) == 2 and len({pt[1] for pt in quad}) == 2:
                axis_aligned += 1
    return axis_aligned, all_squares


def _grid_dimensions(text: str) -> tuple[int, int]:
    """Return (height, width) of non-empty lines in a grid string."""
    lines = [line for line in text.splitlines() if line]
    if not lines:
        return 0, 0
    return len(lines), len(lines[0])


def test_discover_days_loads_day_03() -> None:
    """discover_days() discovers and loads the Day 3 audit specification."""
    specs = discover_days()
    assert 3 in specs
    spec = specs[3]
    assert spec.day == 3
    assert spec.title == "Foggy Forest"
    assert spec.part_two_is_none is False


def test_validate_day_spec_passes() -> None:
    """Verify validate_day_spec() on Day 3 cases and the real input."""
    spec = get_spec()
    cases = validate_day_spec(spec, REPO_ROOT)
    assert len(cases) > 0
    raw_input = (REPO_ROOT / "2026" / "day_03" / "input.txt").read_text(
        encoding="utf-8"
    )
    assert oracle_part_one(raw_input) == 366
    assert oracle_part_two(raw_input) == 1696


def test_build_cases_deterministic_and_complete() -> None:
    """build_cases() is deterministic and covers Tier 1 and Tier 2 suites."""
    cases_first = build_cases()
    cases_second = build_cases()
    assert cases_first == cases_second

    by_id = {case.case_id: case for case in cases_first}
    assert len(by_id) == len(cases_first)

    tier1_cases = [case for case in cases_first if case.tier == "tier1"]
    tier2_cases = [case for case in cases_first if case.tier == "tier2"]
    assert len(tier1_cases) >= 20
    assert len(tier2_cases) >= 18

    # All 10 Part 1 and 8 Part 2 worked examples from problem.txt are covered.
    worked_p1 = [
        case
        for case in tier1_cases
        if case.category == "worked_example" and case.part == 1
    ]
    worked_p2 = [
        case
        for case in tier1_cases
        if case.category == "worked_example" and case.part == 2
    ]
    assert len(worked_p1) == 10
    assert len(worked_p2) == 8

    tier1_categories = {case.category for case in tier1_cases}
    assert {"worked_example", "random_square"} <= tier1_categories

    tier2_categories = {case.category for case in tier2_cases}
    expected_tier2 = {
        "rectangular_wide",
        "rectangular_tall",
        "wide_over_256",
        "tall_over_256",
        "tiny_grid",
        "all_ground",
        "dense_grid",
        "edge_touching_rotated",
        "trailing_blank_lines",
    }
    assert expected_tier2 <= tier2_categories

    # Check key geometric properties of Tier 2 stress grids.
    wide_h, wide_w = _grid_dimensions(by_id["t2_rect_wide_12x40_p1"].text)
    assert wide_h < wide_w
    tall_h, tall_w = _grid_dimensions(by_id["t2_rect_tall_40x12_p1"].text)
    assert tall_h > tall_w
    over_w_h, over_w_w = _grid_dimensions(by_id["t2_wide_20x300_p1"].text)
    assert over_w_w > 256 and over_w_h == 20
    over_h_h, over_h_w = _grid_dimensions(by_id["t2_tall_300x20_p1"].text)
    assert over_h_h > 256 and over_h_w == 20
    assert _grid_dimensions(by_id["t2_tiny_1x1_tree_p1"].text) == (1, 1)
    assert _grid_dimensions(by_id["t2_tiny_2x2_full_p1"].text) == (2, 2)
    assert by_id["t2_trailing_blank_lines_p1"].text.endswith("\n\n")

    # Verify planted corners are trees in over-256 and edge-touching grids.
    for case_id, planted_corners in (
        (
            "t2_wide_20x300_p1",
            (
                (3, 270),
                (3, 278),
                (11, 270),
                (11, 278),
                (2, 285),
                (5, 290),
                (10, 287),
                (7, 282),
            ),
        ),
        (
            "t2_tall_300x20_p1",
            (
                (270, 3),
                (270, 11),
                (278, 3),
                (278, 11),
                (282, 5),
                (285, 10),
                (290, 7),
                (287, 2),
            ),
        ),
        (
            "t2_edge_touching_rotated_p1",
            (
                (0, 0),
                (0, 10),
                (10, 10),
                (10, 0),
                (0, 1),
                (1, 10),
                (10, 9),
                (9, 0),
                (0, 3),
                (3, 10),
                (10, 7),
                (7, 0),
                (0, 5),
                (5, 10),
                (10, 5),
                (5, 0),
                (0, 7),
                (7, 10),
                (10, 3),
                (3, 0),
            ),
        ),
    ):
        grid_rows = [line for line in by_id[case_id].text.splitlines() if line]
        for row_idx, col_idx in planted_corners:
            assert grid_rows[row_idx][col_idx] == "#"


def test_oracle_matches_brute_force_combinations() -> None:
    """Oracles match independent O(T^4) square detection on small grids."""
    grids: list[str] = [
        "",
        "#\n",
        ".\n",
        "####\n",
        "#\n#\n#\n#\n",
        "....\n....\n....\n....\n",
        "##\n##\n",
        "###\n###\n###\n",
        "####\n####\n####\n####\n",
        "#####\n#####\n#####\n#####\n#####\n",
        # Non-square dense grids (3x5, 5x3, 4x6).
        "#####\n#####\n#####\n",
        "###\n###\n###\n###\n###\n",
        "######\n######\n######\n######\n",
    ]

    # Include small cases from build_cases() (<= 25 trees for fast O(T^4)).
    seen_texts = set(grids)
    for case in build_cases():
        if case.text.count("#") <= 25 and case.text not in seen_texts:
            seen_texts.add(case.text)
            grids.append(case.text)

    # Add seeded non-square and square random small grids.
    for seed, height, width, density in (
        (101, 6, 9, 0.35),
        (102, 9, 6, 0.35),
        (103, 7, 7, 0.40),
        (104, 5, 11, 0.30),
        (105, 11, 5, 0.30),
    ):
        rng = random.Random(seed)
        rows = [
            "".join("#" if rng.random() < density else "." for _ in range(width))
            for _ in range(height)
        ]
        grids.append("\n".join(rows) + "\n")

    for grid in grids:
        expected_p1, expected_p2 = _brute_force_counts(grid)
        assert oracle_part_one(grid) == expected_p1
        assert oracle_part_two(grid) == expected_p2


def test_oracle_closed_form_dense_square_grids() -> None:
    """Oracles match closed-form counts on n x n all-tree grids (n=1..15)."""
    for n in range(1, 16):
        grid = "\n".join("#" * n for _ in range(n)) + "\n"
        expected_p1 = sum(k * k for k in range(1, n))
        expected_p2 = n * n * (n * n - 1) // 12
        assert oracle_part_one(grid) == expected_p1
        assert oracle_part_two(grid) == expected_p2
