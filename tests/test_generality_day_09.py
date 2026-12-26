"""Unit tests for the Advent of Code 2026 Day 9 generality audit spec."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
# Add repo root for `uv run pytest` when package=false omits CWD from sys.path.
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generality.days import discover_days
from scripts.generality.days.day_09 import (
    BASE_PRINT_TIME,
    MASK_TO_CHAR,
    build_cases,
    get_spec,
    oracle_part_one,
    oracle_part_two,
    propagate_part_two,
    solve_part_two_solutions,
)
from scripts.generality.runner import validate_day_spec

_EX_6X6 = """\
...#..
......
F...F.
L..7..
......
...#..
"""

_EX_3X3 = """\
F-7
|#|
L-J
"""

_EX_10X10 = """\
..........
.|.F..|...
..|....-..
...L.F-..J
L...#...-.
.....-...|
..7#L..|..
|.........
..||..-.-.
..........
"""


def _independent_part_one(text: str) -> tuple[int, list[str]]:
    """Run an independent tile-domain AC-3 Part 1 solver from problem.txt.

    Maintains the set of valid trace shapes per non-'#' cell and iteratively
    prunes shapes whose directional connectors are unsupported by a neighbor.

    Args:
        text: Raw mainboard sketch.

    Returns:
        Tuple of (total_print_time, resolved_grid_rows).
    """
    conn = {
        "|": frozenset(("N", "S")),
        "-": frozenset(("E", "W")),
        "F": frozenset(("S", "E")),
        "7": frozenset(("S", "W")),
        "L": frozenset(("N", "E")),
        "J": frozenset(("N", "W")),
    }
    dirs = (
        ("N", "S", -1, 0),
        ("S", "N", 1, 0),
        ("E", "W", 0, 1),
        ("W", "E", 0, -1),
    )
    all_shapes = frozenset(conn)

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    height, width = len(lines), len(lines[0])
    domains: list[list[frozenset[str]]] = []
    for row in lines:
        dom_row: list[frozenset[str]] = []
        for char in row:
            if char == "#":
                dom_row.append(frozenset())
            elif char == ".":
                dom_row.append(all_shapes)
            else:
                dom_row.append(frozenset((char,)))
        domains.append(dom_row)

    changed = True
    while changed:
        changed = False
        for r in range(height):
            for c in range(width):
                if lines[r][c] == "#":
                    continue
                cur = domains[r][c]
                allowed = set(cur)
                for d_name, opp_name, dr, dc in dirs:
                    nr, nc = r + dr, c + dc
                    if (
                        not (0 <= nr < height and 0 <= nc < width)
                        or lines[nr][nc] == "#"
                    ):
                        allowed = {s for s in allowed if d_name not in conn[s]}
                    else:
                        nbr_dom = domains[nr][nc]
                        can_connect = any(opp_name in conn[s] for s in nbr_dom)
                        must_connect = all(opp_name in conn[s] for s in nbr_dom)
                        if not can_connect:
                            allowed = {s for s in allowed if d_name not in conn[s]}
                        if must_connect:
                            allowed = {s for s in allowed if d_name in conn[s]}
                new_dom = frozenset(allowed)
                if new_dom != cur:
                    domains[r][c] = new_dom
                    changed = True

    score = 0
    resolved: list[str] = []
    for r in range(height):
        row_chars: list[str] = []
        for c in range(width):
            if lines[r][c] == "#":
                row_chars.append("#")
            elif len(domains[r][c]) == 1:
                shape = next(iter(domains[r][c]))
                row_chars.append(shape)
                score += BASE_PRINT_TIME[shape] * (1 + r + 1000 * c)
            else:
                row_chars.append(".")
        resolved.append("".join(row_chars))
    return score, resolved


def _score_swapped_position_factor(
    req: list[int],
    is_obs: list[bool],
    height: int,
    width: int,
) -> int:
    """Score a board with swapped (1 + col + 1000 * row) position factor."""
    total = 0
    for r in range(height):
        for c in range(width):
            idx = r * width + c
            if is_obs[idx] or req[idx].bit_count() != 2:
                continue
            char = MASK_TO_CHAR[req[idx]]
            total += BASE_PRINT_TIME[char] * (1 + c + 1000 * r)
    return total


def test_discover_days_loads_day_09() -> None:
    """Verify discover_days() loads Day 9 with expected metadata."""
    specs = discover_days()
    assert 9 in specs
    spec = specs[9]
    assert spec.day == 9
    assert spec.title == "Peaceful Parlor"
    assert spec.part_two_is_none is False
    assert spec == get_spec()


def test_validate_day_spec_passes() -> None:
    """Verify validate_day_spec() passes on all cases and real input.txt."""
    spec = get_spec()
    validated_cases = validate_day_spec(spec, REPO_ROOT)
    assert validated_cases == build_cases()
    assert len(validated_cases) > 0

    raw_input = (REPO_ROOT / "2026" / "day_09" / "input.txt").read_text(
        encoding="utf-8"
    )
    assert oracle_part_one(raw_input) == 7983854902
    assert oracle_part_two(raw_input) == 8670422589


def test_worked_examples_exact_answers() -> None:
    """Verify all three Part 1 and both Part 2 worked examples verbatim."""
    assert oracle_part_one(_EX_6X6) == 290521
    assert oracle_part_one(_EX_3X3) == 50104
    assert oracle_part_one(_EX_10X10) == 1853455

    assert oracle_part_two(_EX_6X6) == 662985
    assert oracle_part_two(_EX_3X3) == 50104
    assert oracle_part_two(_EX_10X10) == 2663193


def test_build_cases_deterministic_and_complete() -> None:
    """Verify build_cases() is deterministic and covers all categories."""
    first = build_cases()
    second = build_cases()
    assert first == second

    by_id = {case.case_id: case for case in first}
    assert len(by_id) == len(first)
    assert {case.tier for case in first} == {"tier1", "tier2"}
    assert {case.part for case in first} == {1, 2}

    tier1_categories = {c.category for c in first if c.tier == "tier1"}
    assert {"worked_example", "standard_seeded"} <= tier1_categories

    tier2_categories = {c.category for c in first if c.tier == "tier2"}
    expected_tier2 = {
        "backtracking_required_p2",
        "premature_subloop_trap",
        "zero_obstructions",
        "rectangular_non_square",
        "fully_known_board",
        "all_damaged_forced",
        "high_obstruction_corridors",
        "partial_deduction_zero_new_p1",
    }
    assert expected_tier2 <= tier2_categories


def test_every_generated_board_has_unique_single_loop_and_matches_ac3() -> None:
    """Verify every board has 1 Part 2 loop and matches AC-3 on Part 1."""
    cases = build_cases()
    seen_texts: set[str] = set()
    for case in cases:
        if case.text not in seen_texts:
            seen_texts.add(case.text)
            solutions, _, _, _ = solve_part_two_solutions(case.text, limit=2)
            assert len(solutions) == 1, (
                f"Board for {case.case_id} has {len(solutions)} Part 2 "
                "solutions, expected exactly 1"
            )
        if case.part == 1:
            ac3_score, _ = _independent_part_one(case.text)
            assert str(ac3_score) == case.expected


def test_backtracking_required_p2_cases_stall_propagation_and_subloop() -> None:
    """Verify backtracking_required_p2 cases stall propagation+subloop."""
    bt_cases = [
        case for case in build_cases() if case.category == "backtracking_required_p2"
    ]
    assert len(bt_cases) >= 4
    for case in bt_cases:
        assert case.part == 2
        _, _, _, _, undecided = propagate_part_two(case.text)
        assert undecided > 0, (
            f"{case.case_id} did not stall propagation + subloop avoidance"
        )
        solutions, _, _, _ = solve_part_two_solutions(case.text, limit=2)
        assert len(solutions) == 1


def test_tier2_structural_invariants() -> None:
    """Verify structural invariants for every Tier 2 stress category."""
    cases = build_cases()
    by_id = {case.case_id: case for case in cases}

    # Premature subloop traps: unresolved in Part 1, solved by subloop pruning.
    subloop_cases = [c for c in cases if c.category == "premature_subloop_trap"]
    assert len(subloop_cases) >= 2
    for case in subloop_cases:
        assert case.part == 2
        p1_score, p1_grid = _independent_part_one(case.text)
        assert any("." in row for row in p1_grid)
        assert str(p1_score) != case.expected
        _, _, _, _, undecided = propagate_part_two(case.text)
        assert undecided == 0

    # Zero obstructions: no '#' character anywhere in grid.
    zero_obs_cases = [c for c in cases if c.category == "zero_obstructions"]
    assert len(zero_obs_cases) >= 6
    for case in zero_obs_cases:
        assert "#" not in case.text

    # Rectangular non-square: H != W and row/col position-factor swap differs.
    rect_cases = [c for c in cases if c.category == "rectangular_non_square"]
    assert len(rect_cases) >= 8
    has_wide = False
    has_tall = False
    for case in rect_cases:
        lines = [line.strip() for line in case.text.splitlines() if line.strip()]
        height, width = len(lines), len(lines[0])
        assert height != width
        if width > height:
            has_wide = True
        else:
            has_tall = True
        if case.part == 2:
            solutions, is_obs, h, w = solve_part_two_solutions(case.text, limit=2)
            assert len(solutions) == 1
            swapped = _score_swapped_position_factor(solutions[0], is_obs, h, w)
            assert str(swapped) != case.expected
    assert has_wide and has_tall

    # Fully known boards: zero '.', contain all 6 trace shapes, P1 == P2.
    fk_cases = [c for c in cases if c.category == "fully_known_board"]
    assert len(fk_cases) >= 4
    for case in fk_cases:
        assert "." not in case.text
        assert set("|-F7LJ") <= set(case.text)
    assert (
        by_id["t2_fully_known_4x6_p1"].expected
        == by_id["t2_fully_known_4x6_p2"].expected
    )
    assert (
        by_id["t2_fully_known_6x4_no_obs_p1"].expected
        == by_id["t2_fully_known_6x4_no_obs_p2"].expected
    )

    # All damaged forced: zero intact trace clues in input.
    all_dmg = [c for c in cases if c.category == "all_damaged_forced"]
    assert len(all_dmg) >= 4
    for case in all_dmg:
        assert set(case.text) <= {"#", ".", "\n"}
    assert (
        by_id["t2_all_damaged_full_6x8_p1"].expected
        == by_id["t2_all_damaged_full_6x8_p2"].expected
    )
    assert (
        by_id["t2_all_damaged_p2_only_6x6_p1"].expected
        != by_id["t2_all_damaged_p2_only_6x6_p2"].expected
    )

    # High obstruction corridors: >= 45% '#' density.
    corridor_cases = [c for c in cases if c.category == "high_obstruction_corridors"]
    assert len(corridor_cases) >= 4
    for case in corridor_cases:
        chars = "".join(line.strip() for line in case.text.splitlines() if line.strip())
        assert chars.count("#") / len(chars) >= 0.45

    # Partial deduction zero new P1: exact 0 new deductions on zero-new case.
    zero_new_case = by_id["t2_zero_new_deductions_p1"]
    _, resolved = _independent_part_one(zero_new_case.text)
    raw_lines = [
        line.strip() for line in zero_new_case.text.splitlines() if line.strip()
    ]
    assert resolved == raw_lines
    assert zero_new_case.expected != str(oracle_part_two(zero_new_case.text))

    tiny_case = by_id["t2_tiny_deduction_subset_p1"]
    _, tiny_resolved = _independent_part_one(tiny_case.text)
    tiny_raw = [line.strip() for line in tiny_case.text.splitlines() if line.strip()]
    newly_deduced = sum(
        1
        for r_raw, r_res in zip(tiny_raw, tiny_resolved, strict=True)
        for ch_raw, ch_res in zip(r_raw, r_res, strict=True)
        if ch_raw == "." and ch_res != "."
    )
    assert 1 <= newly_deduced <= 6
    assert any("." in row for row in tiny_resolved)


def test_position_factor_formula_explicit() -> None:
    """Verify exact (1 + row + 1000 * col) position-factor calculation."""
    # Single 2x3 loop:
    # F-7 -> (0,0)=F(5*1=5), (0,1)=-(3*1001=3003), (0,2)=7(7*2001=14007)
    # L-J -> (1,0)=L(11*2=22), (1,1)=-(3*1002=3006), (1,2)=J(13*2002=26026)
    board = "F-7\nL-J\n"
    expected = (
        5 * (1 + 0 + 0)
        + 3 * (1 + 0 + 1000)
        + 7 * (1 + 0 + 2000)
        + 11 * (1 + 1 + 0)
        + 3 * (1 + 1 + 1000)
        + 13 * (1 + 1 + 2000)
    )
    assert oracle_part_one(board) == expected
    assert oracle_part_two(board) == expected

    # Verify problem.txt 26x3 bottom-right J example (factor 2026 -> 26338).
    rows = ["F-7"] + ["|#|"] * 24 + ["L-J"]
    tall_board = "\n".join(rows) + "\n"
    bottom_right_term = 13 * (1 + 25 + 2000)
    assert bottom_right_term == 26338
    without_br_expected = (
        5 * 1
        + 3 * 1001
        + 7 * 2001
        + sum(2 * (1 + r) + 2 * (1 + r + 2000) for r in range(1, 25))
        + 11 * (1 + 25)
        + 3 * (1 + 25 + 1000)
    )
    assert oracle_part_one(tall_board) == without_br_expected + 26338
    assert oracle_part_two(tall_board) == without_br_expected + 26338


@pytest.mark.parametrize(
    "bad_grid",
    [
        "",
        "   \n\n",
        "F-7\n|#\nL-J\n",
        "F-X\n|#|\nL-J\n",
        "###\n###\n###\n",
        "..\n#.\n",
        # Clue pointing out of bounds.
        "J-7\n|#|\nL-J\n",
        # Clue pointing into boundary and obstruction.
        "F|7\n|#|\nL-J\n",
        # In-bounds adjacent clues disagree on shared edge.
        "....\n.F|.\n....\n",
        # Four trace tiles with degree-1 endpoints (propagation dead end).
        "....\n",
    ],
)
def test_oracles_reject_malformed_and_contradictory_grids(
    bad_grid: str,
) -> None:
    """Both oracles raise ValueError on malformed or inconsistent grids."""
    with pytest.raises(ValueError):
        oracle_part_one(bad_grid)
    with pytest.raises(ValueError):
        oracle_part_two(bad_grid)


def test_propagation_contradiction_and_invalid_limit_errors() -> None:
    """Verify _propagate contradiction paths and limit < 1 validation."""
    with pytest.raises(ValueError, match="local degree-2 constraints"):
        oracle_part_one("....\n.F|.\n....\n")
    with pytest.raises(ValueError, match="local degree-2 constraints"):
        oracle_part_one("....\n")
    with pytest.raises(ValueError, match="no valid single-loop"):
        propagate_part_two("....\n")
    with pytest.raises(ValueError, match="Solution limit must be >= 1"):
        solve_part_two_solutions(_EX_3X3, limit=0)


def test_oracle_part_two_rejects_unsolvable_and_ambiguous_boards() -> None:
    """Verify oracle_part_two rejects 0-solution and 2+-solution boards."""
    # Unsolvable single loop: 3x3 all '.' has odd count (9) -> no cycle.
    unsolvable_odd = "...\n...\n...\n"
    with pytest.raises(ValueError, match="no valid single-loop"):
        oracle_part_two(unsolvable_odd)

    # Unsolvable single loop: two disconnected 2x2 loops separated by '#'.
    disconnected_loops = "F7#F7\nLJ#LJ\n"
    with pytest.raises(ValueError, match="no valid single-loop"):
        oracle_part_two(disconnected_loops)

    # Ambiguous board: 4x4 all '.' has multiple distinct Hamiltonian cycles.
    ambiguous_4x4 = "....\n....\n....\n....\n"
    with pytest.raises(ValueError, match="multiple valid single-loop"):
        oracle_part_two(ambiguous_4x4)
