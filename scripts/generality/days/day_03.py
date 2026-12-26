"""Generality audit spec for Advent of Code 2026 Day 3: Foggy Forest."""

from __future__ import annotations

import random

from scripts.generality.spec import DayAuditSpec, TestCase, Tier, normalize_answer

# Worked examples verbatim from 2026/day_03/problem.txt.
_EX_P1_CORNERS = """\
#...#
.....
.....
.....
#...#
"""

_EX_P1_OFFSET = """\
.#..#
.....
.....
.#..#
.....
"""

_EX_P1_UNIT = """\
.....
.....
.##..
.##..
.....
"""

_EX_NOISY = """\
#.###
.##.#
##.##
.#.#.
.##.#
"""

_EX_P1_NESTED = """\
#..#
.##.
.##.
#..#
"""

_EX_P1_SHARED_CORNER = """\
#...#
.....
..#.#
.....
#.#.#
"""

_EX_P1_OVERLAPPING = """\
#...#..
.......
..#...#
.......
#...#..
.......
..#...#
"""

_EX_P1_TWO_SQUARES = """\
.##..
.##.#
.....
#.##.
..##.
"""

_EX_P1_LATTICE = """\
#.#.#
.....
#.#.#
.....
#.#.#
"""

_EX_P1_FULL_5X5 = """\
#####
#####
#####
#####
#####
"""

_EX_P2_TILTED_1_3 = """\
.#...
....#
.....
#....
...#.
"""

_EX_P2_DIAMOND = """\
..#..
.....
#...#
.....
..#..
"""

_EX_P2_TILTED_2_4 = """\
....#..
.......
#......
.......
......#
.......
..#....
"""

_EX_P2_AXIS_LATTICE = """\
#..#..#
.......
.......
#..#..#
.......
.......
#..#..#
"""

_EX_P2_ROTATED_LATTICE = """\
..#....
....#..
.#....#
...#...
#....#.
..#....
....#..
"""

_EX_P2_FULL_7X7 = """\
#######
#######
#######
#######
#######
#######
#######
"""


def _parse_trees(text: str) -> list[tuple[int, int]]:
    """Parse tree coordinates from a forest map in row-major order.

    Args:
        text: Raw grid text containing '#' for trees and '.' for ground.

    Returns:
        Row-major sorted list of (row, col) coordinates for every '#' cell.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return [
        (row_idx, col_idx)
        for row_idx, line in enumerate(lines)
        for col_idx, char in enumerate(line)
        if char == "#"
    ]


def oracle_part_one(text: str) -> int:
    """Count grid-aligned squares whose four corners are trees.

    Each axis-aligned square has a unique top edge (r, c1) -> (r, c2) with
    c1 < c2 and side length d = c2 - c1. Checking whether the matching bottom
    corners (r + d, c1) and (r + d, c2) are also trees counts every square
    exactly once.

    Args:
        text: Raw forest map text.

    Returns:
        Number of grid-aligned squares formed by four trees.
    """
    trees = _parse_trees(text)
    tree_set = set(trees)
    by_row: dict[int, list[int]] = {}
    for row_idx, col_idx in trees:
        by_row.setdefault(row_idx, []).append(col_idx)

    total = 0
    for row_idx, cols in by_row.items():
        row_count = len(cols)
        for i in range(row_count):
            c1 = cols[i]
            for j in range(i + 1, row_count):
                c2 = cols[j]
                side = c2 - c1
                if (row_idx + side, c1) in tree_set and (
                    row_idx + side,
                    c2,
                ) in tree_set:
                    total += 1
    return total


def oracle_part_two(text: str) -> int:
    """Count squares at any rotation whose four corners are trees.

    Under 90-degree clockwise rotation (dr, dc) -> (dc, -dr), the four
    directed edges of any square fall one into each quadrant. Restricting to
    the unique clockwise edge with dr >= 0 and dc > 0 counts every square
    exactly once from row-major sorted tree pairs.

    Args:
        text: Raw forest map text.

    Returns:
        Total number of squares (axis-aligned or rotated) formed by trees.
    """
    trees = _parse_trees(text)
    tree_set = set(trees)
    tree_count = len(trees)
    total = 0
    for i in range(tree_count):
        r1, c1 = trees[i]
        for j in range(i + 1, tree_count):
            r2, c2 = trees[j]
            dc = c2 - c1
            if dc <= 0:
                continue
            dr = r2 - r1
            if (r2 + dc, c2 - dr) in tree_set and (r1 + dc, c1 - dr) in tree_set:
                total += 1
    return total


def _format_grid(rows: list[list[str]]) -> str:
    """Serialize a 2D character grid into a newline-terminated string."""
    return "\n".join("".join(row) for row in rows) + "\n"


def _random_grid(
    height: int,
    width: int,
    density: float,
    seed: int,
    planted_trees: tuple[tuple[int, int], ...] = (),
) -> str:
    """Generate a deterministic seeded random forest map.

    Args:
        height: Number of rows in the grid.
        width: Number of columns in the grid.
        density: Independent probability that each cell is '#'.
        seed: Seed for random.Random.
        planted_trees: Optional (row, col) coordinates forced to '#'.

    Returns:
        Newline-terminated grid string.
    """
    rng = random.Random(seed)
    rows = [
        ["#" if rng.random() < density else "." for _ in range(width)]
        for _ in range(height)
    ]
    for row_idx, col_idx in planted_trees:
        rows[row_idx][col_idx] = "#"
    return _format_grid(rows)


def _filled_grid(height: int, width: int, char: str) -> str:
    """Build a uniform height x width grid filled with char."""
    row = char * width
    return "\n".join(row for _ in range(height)) + "\n"


def _build_edge_touching_rotated_grid() -> str:
    """Build an 11x11 grid with rotated squares touching all four edges."""
    size = 11
    rows = [["." for _ in range(size)] for _ in range(size)]
    boundary_squares = (
        # Outer axis-aligned square touching all four corners.
        ((0, 0), (0, 10), (10, 10), (10, 0)),
        # Rotated square (dr=1, dc=9) touching all four boundary edges.
        ((0, 1), (1, 10), (10, 9), (9, 0)),
        # Rotated square (dr=3, dc=7) touching all four boundary edges.
        ((0, 3), (3, 10), (10, 7), (7, 0)),
        # Diamond (dr=5, dc=5) touching the midpoints of all four edges.
        ((0, 5), (5, 10), (10, 5), (5, 0)),
        # Rotated square (dr=7, dc=3) touching all four boundary edges.
        ((0, 7), (7, 10), (10, 3), (3, 0)),
    )
    for corners in boundary_squares:
        for row_idx, col_idx in corners:
            rows[row_idx][col_idx] = "#"
    return _format_grid(rows)


def _both_parts_cases(
    *,
    case_prefix: str,
    tier: Tier,
    category: str,
    text: str,
    description: str,
    expected_p1: str | None = None,
    expected_p2: str | None = None,
) -> list[TestCase]:
    """Create paired Part 1 and Part 2 TestCase entries for one grid."""
    exp1 = (
        expected_p1
        if expected_p1 is not None
        else normalize_answer(oracle_part_one(text))
    )
    exp2 = (
        expected_p2
        if expected_p2 is not None
        else normalize_answer(oracle_part_two(text))
    )
    return [
        TestCase(
            case_id=f"{case_prefix}_p1",
            tier=tier,
            category=category,
            part=1,
            text=text,
            expected=exp1,
            description=f"{description} (part 1)",
        ),
        TestCase(
            case_id=f"{case_prefix}_p2",
            tier=tier,
            category=category,
            part=2,
            text=text,
            expected=exp2,
            description=f"{description} (part 2)",
        ),
    ]


def build_cases() -> list[TestCase]:
    """Build deterministic Tier 1 and Tier 2 generality test cases for Day 3.

    Returns:
        Ordered list of TestCase objects covering all problem.txt worked
        examples, input-shaped random grids, and valid-spec stress cases.
    """
    cases: list[TestCase] = [
        # Tier 1: All Part 1 worked examples from problem.txt.
        TestCase(
            case_id="t1_example_p1_corners",
            tier="tier1",
            category="worked_example",
            part=1,
            text=_EX_P1_CORNERS,
            expected="1",
            description="Part 1 worked example: 5x5 outer corners (1 square)",
        ),
        TestCase(
            case_id="t1_example_p1_offset",
            tier="tier1",
            category="worked_example",
            part=1,
            text=_EX_P1_OFFSET,
            expected="1",
            description="Part 1 worked example: 5x5 offset square (1 square)",
        ),
        TestCase(
            case_id="t1_example_p1_unit",
            tier="tier1",
            category="worked_example",
            part=1,
            text=_EX_P1_UNIT,
            expected="1",
            description="Part 1 worked example: 5x5 unit square (1 square)",
        ),
        TestCase(
            case_id="t1_example_p1_noisy",
            tier="tier1",
            category="worked_example",
            part=1,
            text=_EX_NOISY,
            expected="1",
            description="Part 1 worked example: 5x5 noisy forest (1 square)",
        ),
        TestCase(
            case_id="t1_example_p1_nested",
            tier="tier1",
            category="worked_example",
            part=1,
            text=_EX_P1_NESTED,
            expected="2",
            description="Part 1 worked example: 4x4 nested squares (2 squares)",
        ),
        TestCase(
            case_id="t1_example_p1_shared_corner",
            tier="tier1",
            category="worked_example",
            part=1,
            text=_EX_P1_SHARED_CORNER,
            expected="2",
            description="Part 1 worked example: 5x5 shared corner (2 squares)",
        ),
        TestCase(
            case_id="t1_example_p1_overlapping",
            tier="tier1",
            category="worked_example",
            part=1,
            text=_EX_P1_OVERLAPPING,
            expected="2",
            description="Part 1 worked example: 7x7 overlapping squares (2 squares)",
        ),
        TestCase(
            case_id="t1_example_p1_two_squares",
            tier="tier1",
            category="worked_example",
            part=1,
            text=_EX_P1_TWO_SQUARES,
            expected="2",
            description="Part 1 worked example: 5x5 two squares (2 squares)",
        ),
        TestCase(
            case_id="t1_example_p1_lattice",
            tier="tier1",
            category="worked_example",
            part=1,
            text=_EX_P1_LATTICE,
            expected="5",
            description="Part 1 worked example: 5x5 3x3 lattice (5 squares)",
        ),
        TestCase(
            case_id="t1_example_p1_full_5x5",
            tier="tier1",
            category="worked_example",
            part=1,
            text=_EX_P1_FULL_5X5,
            expected="30",
            description="Part 1 worked example: 5x5 full forest (30 squares)",
        ),
        # Tier 1: All Part 2 worked examples from problem.txt.
        TestCase(
            case_id="t1_example_p2_axis",
            tier="tier1",
            category="worked_example",
            part=2,
            text=_EX_P1_CORNERS,
            expected="1",
            description="Part 2 worked example: 5x5 axis-aligned square (1 square)",
        ),
        TestCase(
            case_id="t1_example_p2_tilted_1_3",
            tier="tier1",
            category="worked_example",
            part=2,
            text=_EX_P2_TILTED_1_3,
            expected="1",
            description="Part 2 worked example: 5x5 tilted square (1 square)",
        ),
        TestCase(
            case_id="t1_example_p2_diamond",
            tier="tier1",
            category="worked_example",
            part=2,
            text=_EX_P2_DIAMOND,
            expected="1",
            description="Part 2 worked example: 5x5 diamond square (1 square)",
        ),
        TestCase(
            case_id="t1_example_p2_tilted_2_4",
            tier="tier1",
            category="worked_example",
            part=2,
            text=_EX_P2_TILTED_2_4,
            expected="1",
            description="Part 2 worked example: 7x7 tilted square (1 square)",
        ),
        TestCase(
            case_id="t1_example_p2_axis_lattice",
            tier="tier1",
            category="worked_example",
            part=2,
            text=_EX_P2_AXIS_LATTICE,
            expected="6",
            description="Part 2 worked example: 7x7 axis lattice (6 squares)",
        ),
        TestCase(
            case_id="t1_example_p2_rotated_lattice",
            tier="tier1",
            category="worked_example",
            part=2,
            text=_EX_P2_ROTATED_LATTICE,
            expected="6",
            description="Part 2 worked example: 7x7 rotated lattice (6 squares)",
        ),
        TestCase(
            case_id="t1_example_p2_noisy",
            tier="tier1",
            category="worked_example",
            part=2,
            text=_EX_NOISY,
            expected="5",
            description="Part 2 worked example: 5x5 noisy forest (5 squares)",
        ),
        TestCase(
            case_id="t1_example_p2_full_7x7",
            tier="tier1",
            category="worked_example",
            part=2,
            text=_EX_P2_FULL_7X7,
            expected="196",
            description="Part 2 worked example: 7x7 full forest (196 squares)",
        ),
    ]

    # Tier 1: Seeded random square grids matching input.txt shape (141x141).
    for idx, seed in enumerate((20260301, 20260302), start=1):
        grid_text = _random_grid(height=141, width=141, density=0.076, seed=seed)
        cases.extend(
            _both_parts_cases(
                case_prefix=f"t1_random_141x141_s{idx}",
                tier="tier1",
                category="random_square",
                text=grid_text,
                description=f"Seeded random 141x141 forest (seed {seed})",
            )
        )

    # Tier 2: Non-square rectangular grids (wide H < W and tall H > W).
    wide_rect = _random_grid(height=12, width=40, density=0.25, seed=20260311)
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_rect_wide_12x40",
            tier="tier2",
            category="rectangular_wide",
            text=wide_rect,
            description="Non-square wide 12x40 rectangular grid",
        )
    )

    tall_rect = _random_grid(height=40, width=12, density=0.25, seed=20260312)
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_rect_tall_40x12",
            tier="tier2",
            category="rectangular_tall",
            text=tall_rect,
            description="Non-square tall 40x12 rectangular grid",
        )
    )

    # Tier 2: Grids exceeding width/height 141 and 256 with planted squares
    # past coordinate 256 to catch hardcoded dimensions or 8-bit packing.
    wide_300 = _random_grid(
        height=20,
        width=300,
        density=0.07,
        seed=20260321,
        planted_trees=(
            # Axis-aligned square in columns 270..278.
            (3, 270),
            (3, 278),
            (11, 270),
            (11, 278),
            # Rotated square (dr=3, dc=5) in columns 282..290.
            (2, 285),
            (5, 290),
            (10, 287),
            (7, 282),
        ),
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_wide_20x300",
            tier="tier2",
            category="wide_over_256",
            text=wide_300,
            description="Sparse 20x300 grid exceeding width 141 and 256",
        )
    )

    tall_300 = _random_grid(
        height=300,
        width=20,
        density=0.07,
        seed=20260322,
        planted_trees=(
            # Axis-aligned square in rows 270..278.
            (270, 3),
            (270, 11),
            (278, 3),
            (278, 11),
            # Rotated square (dr=3, dc=5) in rows 282..290.
            (282, 5),
            (285, 10),
            (290, 7),
            (287, 2),
        ),
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_tall_300x20",
            tier="tier2",
            category="tall_over_256",
            text=tall_300,
            description="Sparse 300x20 grid exceeding height 141 and 256",
        )
    )

    # Tier 2: Tiny grids (1x1, 2x2, and 1x6 single-row strip).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_tiny_1x1_tree",
            tier="tier2",
            category="tiny_grid",
            text="#\n",
            description="Tiny 1x1 grid with a single tree",
            expected_p1="0",
            expected_p2="0",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_tiny_2x2_full",
            tier="tier2",
            category="tiny_grid",
            text="##\n##\n",
            description="Tiny 2x2 grid filled with trees",
            expected_p1="1",
            expected_p2="1",
        )
    )
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_tiny_1x6_row",
            tier="tier2",
            category="tiny_grid",
            text="######\n",
            description="Single-row 1x6 grid with six trees",
            expected_p1="0",
            expected_p2="0",
        )
    )

    # Tier 2: All-ground grid (zero trees, zero squares).
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_all_ground_10x10",
            tier="tier2",
            category="all_ground",
            text=_filled_grid(10, 10, "."),
            description="Empty 10x10 all-ground grid with zero trees",
            expected_p1="0",
            expected_p2="0",
        )
    )

    # Tier 2: Dense all-tree 15x15 grid.
    # Axis-aligned: sum_{k=1}^{14} k^2 = 1015.
    # All orientations: 15^2 * (15^2 - 1) / 12 = 4200.
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_dense_15x15",
            tier="tier2",
            category="dense_grid",
            text=_filled_grid(15, 15, "#"),
            description="Dense 15x15 all-tree grid",
            expected_p1="1015",
            expected_p2="4200",
        )
    )

    # Tier 2: Rotated squares touching all four boundary edges.
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_edge_touching_rotated",
            tier="tier2",
            category="edge_touching_rotated",
            text=_build_edge_touching_rotated_grid(),
            description="11x11 grid with rotated squares touching all four edges",
            expected_p1="1",
            expected_p2="5",
        )
    )

    # Tier 2: Trailing blank lines after a valid grid.
    trailing_grid = _EX_NOISY + "\n\n"
    cases.extend(
        _both_parts_cases(
            case_prefix="t2_trailing_blank_lines",
            tier="tier2",
            category="trailing_blank_lines",
            text=trailing_grid,
            description="Valid 5x5 noisy grid with trailing blank lines",
            expected_p1="1",
            expected_p2="5",
        )
    )

    return cases


def get_spec() -> DayAuditSpec:
    """Return the DayAuditSpec for Advent of Code 2026 Day 3."""
    return DayAuditSpec(
        day=3,
        title="Foggy Forest",
        oracle_part_one=oracle_part_one,
        oracle_part_two=oracle_part_two,
        build_cases=build_cases,
    )
