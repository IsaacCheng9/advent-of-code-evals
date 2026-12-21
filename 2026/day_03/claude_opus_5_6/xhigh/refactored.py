"""Solve Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path

CELL_TO_BIT = str.maketrans("#.", "10")


def count_squares(text: str, *, allow_rotated: bool) -> int:
    """Count the squares with a tree at all four corners.

    Pack the map into one integer with a bit per cell, so that a single shift
    compares every cell with the cell at a fixed offset from it.

    Args:
        text: Map of the forest, with trees marked as "#".
        allow_rotated: Whether to include squares that are not grid-aligned.

    Returns:
        The number of squares in the map.
    """
    rows = text.split()
    width = len(rows[0])
    max_span = min(len(rows), width)

    # Pad each row to double width with empty cells, so that an offset past
    # either edge lands on padding instead of a tree in a neighbouring row.
    stride = 2 * width
    cells = "".join(row.ljust(stride, ".") for row in rows)
    trees = int(cells.translate(CELL_TO_BIT), 2)

    # Walking clockwise around any square, exactly one side heads right without
    # heading up. Trying only those sides counts each square once. The square's
    # bounding box is right + down cells wider and taller than a single cell,
    # which limits the sides that can fit in the map.
    count = 0
    for right in range(1, max_span):
        for down in range(max_span - right if allow_rotated else 1):
            # Find the sides with a tree at both ends, then match each one with
            # its opposite side, which is one 90-degree turn of the side away.
            sides = trees & (trees >> (down * stride + right))
            squares = sides & (sides >> (right * stride - down))
            count += squares.bit_count()
    return count


def part_one(text: str) -> int:
    """Count the grid-aligned squares with a tree at all four corners."""
    return count_squares(text, allow_rotated=False)


def part_two(text: str) -> int:
    """Count the squares at any rotation with a tree at all four corners."""
    return count_squares(text, allow_rotated=True)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
