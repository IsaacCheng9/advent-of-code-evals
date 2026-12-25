"""Solve Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path


def _count_squares(text: str, *, allow_rotation: bool) -> int:
    """Count squares by matching pairs of parallel sides in a bitmap.

    Args:
        text: Rectangular map with '#' for trees and '.' for ground.
        allow_rotation: Include tilted squares as well as grid-aligned ones.

    Returns:
        The number of squares with trees at all four corners.
    """
    rows = text.split()
    if not rows:
        return 0

    width = len(rows[0])
    limit = min(width, len(rows))
    # Pad by the largest possible horizontal displacement so a shift
    # cannot mistake a tree in the next row for one in the current row.
    padding = "0" * (limit - 1)
    stride = width + len(padding)
    cells = padding.join(rows).replace("#", "1").replace(".", "0")
    trees = int(cells, 2)

    total = 0
    for span in range(1, limit):
        # Select the unique side pointing right and either level or down.
        # Its horizontal and vertical steps sum to the bounding box span.
        for dy in range(span if allow_rotation else 1):
            dx = span - dy
            side = dy * stride + dx
            # Rotate (dx, dy) clockwise to (-dy, dx) to reach the other side.
            perpendicular = dx * stride - dy
            pairs = trees & (trees >> side)
            total += (pairs & (pairs >> perpendicular)).bit_count()
    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at each corner.

    Args:
        text: Forest map with '#' for trees and '.' for ground.

    Returns:
        The number of grid-aligned squares.
    """
    return _count_squares(text, allow_rotation=False)


def part_two(text: str) -> int:
    """Count squares at any rotation with a tree at each corner.

    Args:
        text: Forest map with '#' for trees and '.' for ground.

    Returns:
        The number of squares, including grid-aligned ones.
    """
    return _count_squares(text, allow_rotation=True)


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
