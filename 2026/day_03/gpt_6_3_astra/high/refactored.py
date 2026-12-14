"""Solve Advent of Code 2026 Day 3, Foggy Forest."""

import sys

_TREE_BITS = str.maketrans(".#", "01")


def _count_squares(text: str, *, include_rotated: bool) -> int:
    """Count squares by matching two parallel edges in a bitmap.

    Args:
        text: The rectangular forest map, with '#' for trees and '.' for ground.
        include_rotated: Whether to include tilted squares.

    Returns:
        The number of distinct squares with trees at all four corners.
    """
    rows = text.splitlines()
    if not rows:
        return 0

    height, width = len(rows), len(rows[0])
    # Put (x, y) at bit y * width + x so right shifts align later cells.
    trees = int("".join(rows).translate(_TREE_BITS)[::-1], 2)
    first_column = int(("0" * (width - 1) + "1") * height, 2)

    total = 0
    for span in range(1, min(width, height)):
        # Repeat width - span ones per row for all legal bounding box starts.
        starts = first_column * ((1 << (width - span)) - 1)

        # Choose the unique clockwise edge (dx, dy) with dx > 0 and dy >= 0.
        # Its perpendicular (-dy, dx) makes the bounding box span dx + dy.
        for dy in range(span if include_rotated else 1):
            dx = span - dy
            edges = trees & (trees >> (dy * width + dx))
            squares = edges & (edges >> (dx * width - dy))
            if squares:
                # The top vertex is dy columns from the box's left edge.
                # Exclude matches that wrap across a row boundary.
                total += (squares & (starts << dy)).bit_count()
    return total


def part_one(text: str) -> int | str:
    """Count grid-aligned squares.

    Args:
        text: The forest map.

    Returns:
        The number of grid-aligned squares with trees at all four corners.
    """
    return _count_squares(text, include_rotated=False)


def part_two(text: str) -> int | str:
    """Count squares at every rotation.

    Args:
        text: The forest map.

    Returns:
        The number of squares, including grid-aligned ones.
    """
    return _count_squares(text, include_rotated=True)


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
