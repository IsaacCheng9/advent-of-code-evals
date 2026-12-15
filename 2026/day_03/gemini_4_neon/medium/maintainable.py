"""Advent of Code 2026 Day 3: Foggy Forest."""

from itertools import combinations, groupby
from operator import itemgetter
from pathlib import Path

TREE = "#"

type Point = tuple[int, int]


def _parse_trees(text: str) -> list[Point]:
    """Extract tree coordinates in row-major order from a grid map.

    Args:
        text: Puzzle input containing '#' for trees and '.' for ground.

    Returns:
        Sorted list of (row, col) coordinates for every tree cell.
    """
    rows = [line.strip() for line in text.splitlines() if line.strip()]
    return [
        (row, col)
        for row, line in enumerate(rows)
        for col, cell in enumerate(line)
        if cell == TREE
    ]


def part_one(text: str) -> int:
    """Count grid-aligned squares with trees at all four corners.

    Args:
        text: Puzzle input containing '#' for trees and '.' for ground.

    Returns:
        Total number of grid-aligned squares formed by four trees.
    """
    trees = _parse_trees(text)
    tree_set = set(trees)
    count = 0

    for row, row_trees in groupby(trees, key=itemgetter(0)):
        cols = [col for _, col in row_trees]
        for col_left, col_right in combinations(cols, 2):
            bottom_row = row + (col_right - col_left)
            if (bottom_row, col_left) in tree_set and (
                bottom_row,
                col_right,
            ) in tree_set:
                count += 1

    return count


def part_two(text: str) -> int:
    """Count squares at any rotation with trees at all four corners.

    Each square has a unique lexicographically smallest corner A = (r1, c1).
    Its right-or-lower-right neighbour B = (r1 + dr, c1 + dc) satisfies
    dr >= 0 and dc > 0, which uniquely determines the other two corners via
    a 90-degree rotation (dc, -dr). Runs in O(T^2) time for T trees.

    Args:
        text: Puzzle input containing '#' for trees and '.' for ground.

    Returns:
        Total number of squares at any rotation formed by four trees.
    """
    trees = _parse_trees(text)
    tree_set = set(trees)
    count = 0

    for (r1, c1), (r2, c2) in combinations(trees, 2):
        dc = c2 - c1
        if dc <= 0:
            continue
        dr = r2 - r1
        if (r1 + dc, c1 - dr) in tree_set and (r2 + dc, c2 - dr) in tree_set:
            count += 1

    return count


def main() -> None:
    """Run both parts against the puzzle input file."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
