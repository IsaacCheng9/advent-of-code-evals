"""Solve Advent of Code 2026 Day 3: Foggy Forest."""

from itertools import combinations
from pathlib import Path


def parse_row_masks(text: str) -> list[int]:
    """Encode each map row as a bitmask with a set bit for every tree."""
    binary_digits = str.maketrans("#.", "10")
    return [int(line, 2) for line in text.translate(binary_digits).split()]


def parse_trees(text: str) -> list[tuple[int, int]]:
    """List the (row, column) position of every tree in reading order."""
    return [
        (row, col)
        for row, line in enumerate(text.split())
        for col, cell in enumerate(line)
        if cell == "#"
    ]


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at all four corners.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The number of grid-aligned squares of any size in the map.
    """
    row_masks = parse_row_masks(text)
    squares = 0
    for (top, top_mask), (bottom, bottom_mask) in combinations(enumerate(row_masks), 2):
        side = bottom - top
        # A set bit marks a column with trees in both rows, which forms a
        # vertical side. Shifting by the side length lines up each vertical
        # side with the one that would complete its square.
        vertical_sides = top_mask & bottom_mask
        squares += (vertical_sides & (vertical_sides >> side)).bit_count()
    return squares


def part_two(text: str) -> int:
    """Count squares at any rotation with a tree at all four corners.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The number of squares of any size and rotation in the map.
    """
    trees = parse_trees(text)
    tree_positions = set(trees)
    squares = 0
    # Treat each pair of trees as one side of a square. Reading order means
    # the second tree is never above the first, so down is never negative.
    for (row_a, col_a), (row_b, col_b) in combinations(trees, 2):
        down, right = row_b - row_a, col_b - col_a
        # Walking around a square turns the side by 90 degrees each time, so
        # exactly one of its four sides has right > 0 and down >= 0. Count
        # the square only from that side. Turning (down, right) gives
        # (right, -down), which leads from each known corner to a missing one.
        if (
            right > 0
            and (row_a + right, col_a - down) in tree_positions
            and (row_b + right, col_b - down) in tree_positions
        ):
            squares += 1
    return squares


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
