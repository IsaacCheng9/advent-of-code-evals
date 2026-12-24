"""Solve Advent of Code 2026 Day 3, Foggy Forest."""

import sys

TREE_BITS = str.maketrans(".#", "01")


def _count_squares(text: str, *, allow_rotation: bool) -> int:
    """Count squares by matching pairs of parallel edges in a bitmap.

    Args:
        text: The rectangular forest map.
        allow_rotation: Include tilted squares alongside grid-aligned ones.

    Returns:
        The number of distinct squares with trees at all four corners.
    """
    rows = text.splitlines()
    if not rows:
        return 0

    # Pad rows so horizontal shifts cannot wrap into the next row.
    width = len(rows[0])
    stride = 2 * width
    trees = int(("." * width).join(rows).translate(TREE_BITS), 2)

    # Each square has one clockwise edge (dx, dy) pointing right and
    # level or down. Its bounding box spans dx + dy in both directions.
    total = 0
    for span in range(1, min(width, len(rows))):
        for dy in range(span if allow_rotation else 1):
            dx = span - dy
            # Rotate (dx, dy) clockwise to get the other side (-dy, dx).
            side = dy * stride + dx
            perpendicular = dx * stride - dy

            # Shift farther first to keep the intermediate bitmap small.
            if side < perpendicular:
                side, perpendicular = perpendicular, side
            edges = trees & (trees >> side)
            total += (edges & (edges >> perpendicular)).bit_count()
    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of grid-aligned squares with trees at all four corners.
    """
    return _count_squares(text, allow_rotation=False)


def part_two(text: str) -> int:
    """Count squares at every rotation.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of squares with trees at all four corners, including
        grid-aligned squares.
    """
    return _count_squares(text, allow_rotation=True)


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
