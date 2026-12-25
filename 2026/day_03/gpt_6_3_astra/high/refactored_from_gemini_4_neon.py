"""Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path

_TREE_TO_BIT = str.maketrans("#.", "10")


def _count_squares(text: str, *, allow_rotation: bool) -> int:
    """Count squares by matching pairs of parallel edges in a bitmap.

    Args:
        text: Forest map with '#' for trees and '.' for ground.
        allow_rotation: Include tilted squares alongside grid-aligned ones.

    Returns:
        The number of squares with a tree at every corner.
    """
    rows = text.split()
    width = max(map(len, rows), default=0)
    max_span = min(width, len(rows)) - 1
    if max_span < 1:
        return 0

    # Pad each row so horizontal shifts cannot wrap into a neighbouring row.
    # Put the top-left cell at bit zero, with bit indices increasing rightwards.
    stride = width + max_span
    grid = "".join(row.ljust(stride, ".") for row in rows)
    trees = int(grid.translate(_TREE_TO_BIT)[::-1], 2)

    # Choose the unique edge pointing right and either down or horizontally.
    # Its horizontal and vertical runs sum to the width of the bounding box.
    total = 0
    for span in range(1, max_span + 1):
        for down in range(span if allow_rotation else 1):
            right = span - down
            edge = down * stride + right
            starts = trees & (trees >> edge)

            # Rotate (right, down) clockwise to (-down, right). Two edge
            # starts separated by this offset form opposite sides of a square.
            perpendicular = right * stride - down
            total += (starts & (starts >> perpendicular)).bit_count()

    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares.

    Args:
        text: Forest map.

    Returns:
        The number of grid-aligned squares with trees at all four corners.
    """
    return _count_squares(text, allow_rotation=False)


def part_two(text: str) -> int:
    """Count squares at any rotation.

    Args:
        text: Forest map.

    Returns:
        The number of squares with trees at all four corners.
    """
    return _count_squares(text, allow_rotation=True)


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
