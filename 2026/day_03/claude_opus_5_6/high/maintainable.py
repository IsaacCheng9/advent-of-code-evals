"""Solve Advent of Code 2026 Day 3: Foggy Forest."""

from collections.abc import Iterator
from itertools import combinations
from pathlib import Path

TREE = "#"

type Position = tuple[int, int]


def parse_trees(text: str) -> list[Position]:
    """Return the (row, column) of every tree in reading order."""
    return [
        (row, col)
        for row, line in enumerate(text.splitlines())
        for col, cell in enumerate(line)
        if cell == TREE
    ]


def find_square_tilts(trees: list[Position]) -> Iterator[int]:
    """Find every square, at any rotation, with a tree at all four corners.

    Following a square's sides clockwise, each is the previous one turned by
    90 degrees. Exactly one of the four therefore points rightwards without
    also pointing up, so finding squares by that side finds each of them once.

    Args:
        trees: Tree positions in reading order.

    Yields:
        The number of rows that the square's identifying side descends, which
        is zero when the square is grid-aligned.
    """
    tree_positions = set(trees)
    # Reading order means that the end is never above the start.
    for (start_row, start_col), (end_row, end_col) in combinations(trees, 2):
        down = end_row - start_row
        right = end_col - start_col
        if right <= 0:
            continue

        # Turning the side (down, right) clockwise gives (right, -down), which
        # leads from each end of the side to one of the other two corners.
        if (start_row + right, start_col - down) in tree_positions and (
            end_row + right,
            end_col - down,
        ) in tree_positions:
            yield down


def part_one(text: str) -> int:
    """Count the grid-aligned squares with a tree at all four corners."""
    return sum(tilt == 0 for tilt in find_square_tilts(parse_trees(text)))


def part_two(text: str) -> int:
    """Count the squares at any rotation with a tree at all four corners."""
    return sum(1 for _ in find_square_tilts(parse_trees(text)))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
