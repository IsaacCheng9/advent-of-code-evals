"""Solve Advent of Code 2026 Day 3, Foggy Forest."""

import sys

TREE_BITS = str.maketrans(".#", "01")


def _count_squares(text: str, *, include_rotated: bool) -> int:
    """Count squares by matching pairs of parallel edges.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.
        include_rotated: Allow the first edge to slope downwards.

    Returns:
        The number of distinct squares with a tree at every corner.
    """
    rows = text.splitlines()
    if not rows:
        return 0

    max_span = min(len(rows), len(rows[0])) - 1
    # Pad by the largest possible horizontal shift to prevent row wrap.
    # Shift right by one bit to move right, or by one stride to move down.
    stride = len(rows[0]) + max_span
    trees = int(("." * max_span).join(rows).translate(TREE_BITS), 2)

    # Choose the unique clockwise edge (dx, dy) with dx > 0 and dy >= 0.
    # The square spans dx + dy columns and rows between its extreme corners.
    total = 0
    for dx in range(1, max_span + 1):
        max_dy = max_span - dx if include_rotated else 0
        for dy in range(max_dy + 1):
            # Match the ends of parallel edges separated by (-dy, dx),
            # the original edge rotated clockwise by 90 degrees.
            edge_offset = dy * stride + dx
            opposite_offset = dx * stride - dy
            edges = trees & (trees >> edge_offset)
            total += (edges & (edges >> opposite_offset)).bit_count()
    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at every corner.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of grid-aligned squares.
    """
    return _count_squares(text, include_rotated=False)


def part_two(text: str) -> int:
    """Count squares at any rotation with a tree at every corner.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of distinct squares, including grid-aligned ones.
    """
    return _count_squares(text, include_rotated=True)


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
