"""Solve Advent of Code 2026 Day 3: Foggy Forest.

Every square has exactly one top side: the side that runs rightwards, either
level or sloping down, when walking the square clockwise. Both parts count
squares by their top sides, so that no square is counted more than once.
"""

from itertools import combinations, groupby
from pathlib import Path
from typing import NamedTuple


class Position(NamedTuple):
    """Locate a tree in the map, ordered by row and then column."""

    row: int
    col: int


def parse_trees(text: str) -> set[Position]:
    """Return the position of every tree in the map."""
    return {
        Position(row, col)
        for row, line in enumerate(text.splitlines())
        for col, cell in enumerate(line)
        if cell == "#"
    }


def is_top_of_square(trees: set[Position], left: Position, right: Position) -> bool:
    """Return whether the square below a top side has trees at its corners."""
    d_row = right.row - left.row
    d_col = right.col - left.col

    # Turning the top side clockwise by 90 degrees maps (d_row, d_col) to
    # (d_col, -d_row), which leads from each end down to a bottom corner.
    return (left.row + d_col, left.col - d_row) in trees and (
        right.row + d_col,
        right.col - d_row,
    ) in trees


def part_one(text: str) -> int:
    """Count the grid-aligned squares with a tree at all four corners."""
    trees = parse_trees(text)
    return sum(
        is_top_of_square(trees, left, right)
        for _, row_trees in groupby(sorted(trees), key=lambda tree: tree.row)
        for left, right in combinations(row_trees, 2)
    )


def part_two(text: str) -> int:
    """Count the squares at any rotation with a tree at all four corners."""
    trees = parse_trees(text)

    # Sorting puts the higher tree of each pair first, so a pair is a top side
    # whenever it also runs rightwards.
    return sum(
        is_top_of_square(trees, first, second)
        for first, second in combinations(sorted(trees), 2)
        if first.col < second.col
    )


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
