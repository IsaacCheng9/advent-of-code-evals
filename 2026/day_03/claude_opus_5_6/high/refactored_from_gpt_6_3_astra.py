"""Solve Advent of Code 2026 Day 3, Foggy Forest."""

import sys

TREE_BITS = str.maketrans(".#", "01")


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at every corner.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of squares of all side lengths.
    """
    return _count_squares(text, include_rotated=False)


def part_two(text: str) -> int:
    """Count squares at every rotation with a tree at every corner.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of distinct squares, including grid-aligned ones.
    """
    return _count_squares(text, include_rotated=True)


def _count_squares(text: str, *, include_rotated: bool) -> int:
    """Count squares by overlaying shifted copies of the whole map.

    Pack the map into one integer with a tree at (row, column) stored in bit
    row * width + column. Moving by (dx, dy) is then a shift by
    dy * width + dx, so each square shape is tested everywhere at once.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.
        include_rotated: Whether to count squares that are not grid-aligned.

    Returns:
        The number of distinct squares.
    """
    rows = text.split()
    if not rows:
        return 0

    height, width = len(rows), len(rows[0])
    # Parsing puts the last tree in bit 0. This turns the map by 180 degrees,
    # which preserves every square.
    trees = int("".join(rows).translate(TREE_BITS), 2)
    first_column = sum(1 << row * width for row in range(height))

    total = 0
    # Each square has one side running right by dx > 0 and down by dy >= 0.
    # Its corners then spread over span = dx + dy steps in both directions.
    for span in range(1, min(width, height)):
        # Keep leftmost corners whose bounding box fits within the row, so
        # that no square wraps around the edge of the map.
        leftmost = first_column * ((1 << width - span) - 1)
        for dy in range(span if include_rotated else 1):
            dx = span - dy
            sides = trees & (trees >> dy * width + dx)
            # The upper side starts (dy, -dx) away from the lower-left one.
            lower_sides = sides & leftmost
            upper_sides = lower_sides >> dx * width - dy
            total += (sides & upper_sides).bit_count()
    return total


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
