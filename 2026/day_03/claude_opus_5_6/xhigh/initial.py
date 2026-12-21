"""Solve Advent of Code 2026 Day 3: Foggy Forest."""

from itertools import combinations
from pathlib import Path


def parse_trees(text: str) -> set[tuple[int, int]]:
    """Return the (row, column) position of every tree in the map."""
    return {
        (row, col)
        for row, line in enumerate(text.split())
        for col, cell in enumerate(line)
        if cell == "#"
    }


def part_one(text: str) -> int | str:
    """Count the grid-aligned squares with a tree at all four corners."""
    trees = parse_trees(text)
    cols_by_row: dict[int, list[int]] = {}
    for row, col in sorted(trees):
        cols_by_row.setdefault(row, []).append(col)

    # Treat each pair of trees in a row as a top edge, which fixes the side
    # length and so the only possible bottom edge. Each square has one top
    # edge, so it is counted exactly once.
    return sum(
        (row + right - left, left) in trees and (row + right - left, right) in trees
        for row, cols in cols_by_row.items()
        for left, right in combinations(cols, 2)
    )


def part_two(text: str) -> int | str:
    """Count the squares at any rotation with a tree at all four corners."""
    trees = parse_trees(text)

    # Walking a square clockwise turns its side vector by 90 degrees at each
    # corner, so exactly one side heads rightwards without heading upwards.
    # Only accept that side, so that each square is counted exactly once. Row
    # order already guarantees that the side does not head upwards.
    count = 0
    for (row, col), (next_row, next_col) in combinations(sorted(trees), 2):
        d_row, d_col = next_row - row, next_col - col
        if (
            d_col > 0
            and (row + d_col, col - d_row) in trees
            and (next_row + d_col, next_col - d_row) in trees
        ):
            count += 1
    return count


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
