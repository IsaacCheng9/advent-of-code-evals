"""Solve Advent of Code 2026 Day 3, Foggy Forest."""

import sys


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at every corner.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of squares of all side lengths.
    """
    table = str.maketrans(".#", "01")
    rows = [int(line.translate(table), 2) for line in text.splitlines()]
    total = 0
    for bottom, row in enumerate(rows):
        for top in range(bottom):
            side = bottom - top
            # Pair shared tree columns exactly one side length apart.
            shared = row & rows[top]
            total += (shared & (shared >> side)).bit_count()
    return total


def part_two(text: str) -> int:
    """Count squares at every rotation with a tree at every corner.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of distinct squares, including grid-aligned ones.
    """
    rows = text.splitlines()
    if not rows:
        return 0

    # Pad each row to prevent horizontal shifts from wrapping into trees.
    width = len(rows[0])
    stride = 2 * width
    trees = int(("." * width).join(rows).translate(str.maketrans(".#", "01")), 2)

    # Choose the unique clockwise edge pointing right and level or down.
    # Its bounding square spans dx + dy columns and rows between extremes.
    total = 0
    for span in range(1, min(width, len(rows))):
        for dy in range(span):
            dx = span - dy
            edges = trees & (trees >> (dy * stride + dx))
            # Match parallel edges separated by the rotated vector (-dy, dx).
            total += (edges & (edges >> (dx * stride - dy))).bit_count()
    return total


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
