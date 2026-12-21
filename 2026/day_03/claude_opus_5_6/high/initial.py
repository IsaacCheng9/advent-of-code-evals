"""Solve Advent of Code 2026 Day 3: Foggy Forest."""

from itertools import combinations
from pathlib import Path


def part_one(text: str) -> int | str:
    """Count grid-aligned squares with a tree at all four corners.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The number of squares of any size in the map.
    """
    # Encode each row as a bitmask with one bit per column.
    rows = [int(line.replace("#", "1").replace(".", "0"), 2) for line in text.split()]
    total = 0
    for (top, top_row), (bottom, bottom_row) in combinations(enumerate(rows), 2):
        # Keep columns with trees in both rows, then pair each with the column
        # one side length away by shifting the mask over itself.
        shared = top_row & bottom_row
        total += (shared & (shared >> (bottom - top))).bit_count()
    return total


def part_two(text: str) -> int | str:
    """Count squares at any rotation with a tree at all four corners.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The number of squares of any size and rotation in the map.
    """
    trees = [
        (row, col)
        for row, line in enumerate(text.split())
        for col, cell in enumerate(line)
        if cell == "#"
    ]
    tree_set = set(trees)
    total = 0
    # Trees are in reading order, so the second is never above the first.
    for (row_a, col_a), (row_b, col_b) in combinations(trees, 2):
        height, width = row_b - row_a, col_b - col_a
        # Turning a side by 90 degrees gives the next side, so exactly one of
        # the four sides points right and not up. Count each square there.
        if (
            width > 0
            and (row_a + width, col_a - height) in tree_set
            and (row_b + width, col_b - height) in tree_set
        ):
            total += 1
    return total


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
