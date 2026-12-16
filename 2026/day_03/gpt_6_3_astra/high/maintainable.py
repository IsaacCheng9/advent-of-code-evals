"""Solve Advent of Code 2026 Day 3, Foggy Forest."""

import sys


def _count_squares(text: str, *, include_rotated: bool) -> int:
    """Count squares by matching pairs of parallel edges.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.
        include_rotated: Allow the first edge to slope down to the right.

    Returns:
        The number of distinct squares with trees at all four corners.
    """
    rows = text.splitlines()
    if not rows:
        return 0

    # Store one bit per cell, with the top left in the highest bit position.
    # Pad between rows so a horizontal shift cannot wrap into the next row.
    width = len(rows[0])
    padding = "." * width
    stride = width + len(padding)
    cells = padding.join(rows)
    trees = int(cells.translate(str.maketrans(".#", "01")), 2)

    # Count each square from its only clockwise edge with dx > 0 and dy >= 0.
    # The bounding box spans dx + dy steps along each axis.
    total = 0
    for span in range(1, min(width, len(rows))):
        for dy in range(span if include_rotated else 1):
            dx = span - dy

            # Shift by (dx, dy) to mark the end of every tree-to-tree edge.
            edge_shift = dy * stride + dx
            edge_ends = trees & (trees >> edge_shift)

            # Rotate (dx, dy) clockwise to (-dy, dx) to find opposite edges.
            perpendicular_shift = dx * stride - dy
            opposite_ends = edge_ends >> perpendicular_shift
            total += (edge_ends & opposite_ends).bit_count()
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
        The number of squares, including grid-aligned ones.
    """
    return _count_squares(text, include_rotated=True)


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
