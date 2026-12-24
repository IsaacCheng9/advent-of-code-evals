"""Solve Advent of Code 2026 Day 3, Foggy Forest."""

import sys

_TREE_BITS = str.maketrans(".#", "01")


def _count_squares(text: str, *, allow_rotation: bool) -> int:
    """Count squares by matching parallel edges in a bitmap of the forest.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.
        allow_rotation: Include tilted squares alongside grid-aligned ones.

    Returns:
        The number of distinct squares with trees at all four corners.
    """
    rows = text.splitlines()
    if len(rows) < 2 or len(rows[0]) < 2:
        return 0

    # Pack rows from top to bottom. Insert enough empty columns to stop
    # even the widest square from wrapping into the next row.
    width = len(rows[0])
    max_span = min(width, len(rows)) - 1
    stride = width + max_span
    trees = int(("." * max_span).join(rows).translate(_TREE_BITS), 2)

    total = 0
    for span in range(1, max_span + 1):
        # Start at the topmost corner (top left for aligned squares).
        # Its clockwise edge goes right by dx and down by dy. The bounding
        # box spans dx + dy in both directions, with dx strictly positive.
        for dy in range(span if allow_rotation else 1):
            dx = span - dy
            # Convert the edge (dx, dy) and its quarter turn (-dy, dx)
            # to bit offsets. Shift farther first to shorten the bitmap.
            first = dy * stride + dx
            second = dx * stride - dy
            if first < second:
                first, second = second, first

            # Match tree pairs, then count pairs with an opposite edge.
            pairs = trees & (trees >> first)
            total += (pairs & (pairs >> second)).bit_count()
    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares on the forest map.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of grid-aligned squares with a tree at every corner.
    """
    return _count_squares(text, allow_rotation=False)


def part_two(text: str) -> int:
    """Count squares at every rotation on the forest map.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of distinct squares, including grid-aligned ones.
    """
    return _count_squares(text, allow_rotation=True)


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
