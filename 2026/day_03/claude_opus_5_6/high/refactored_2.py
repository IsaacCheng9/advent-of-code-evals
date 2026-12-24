"""Solve Advent of Code 2026 Day 3: Foggy Forest.

The whole map is packed into one integer with a bit per cell, so a single shift
and AND tests every tree at once for a neighbour at a given offset.
"""

from pathlib import Path


def count_squares(text: str, *, allow_rotated: bool) -> int:
    """Count squares with a tree at all four corners.

    Every square has exactly one side whose offset has `rows >= 0` and
    `cols > 0`, as each quarter turn maps the offset `(rows, cols)` to
    `(cols, -rows)`. Enumerating only those offsets counts each square once.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.
        allow_rotated: Whether to include squares that are not grid-aligned.

    Returns:
        The number of matching squares of any size.
    """
    lines = text.split()
    width = len(lines[0])
    max_side = min(len(lines), width)
    # Bit `row * width + col` holds a cell, counting from the bottom right.
    # This turns the map by 180 degrees, which preserves its squares.
    trees = int("".join(lines).replace("#", "1").replace(".", "0"), 2)

    # Shifts can wrap into an adjacent row, so keep versions of the map without
    # the first `n` columns to discard corners that crossed the edge.
    first_col = sum(1 << (row * width) for row in range(len(lines)))
    full_row = (1 << width) - 1
    trees_from_col = [
        trees & (first_col * (full_row >> n << n)) for n in range(max_side)
    ]

    total = 0
    for cols in range(1, max_side):
        # The square spans `rows + cols` further rows and columns, so stop
        # once it no longer fits in the map.
        for rows in range(max_side - cols if allow_rotated else 1):
            # Mark trees with another tree at offset (rows, cols), then find
            # pairs of such sides separated by the offset (cols, -rows).
            sides = trees & (trees_from_col[cols] >> (rows * width + cols))
            opposite_sides = sides >> (cols * width - rows)
            total += (sides & opposite_sides & trees_from_col[rows]).bit_count()
    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at all four corners."""
    return count_squares(text, allow_rotated=False)


def part_two(text: str) -> int:
    """Count squares at any rotation with a tree at all four corners."""
    return count_squares(text, allow_rotated=True)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
