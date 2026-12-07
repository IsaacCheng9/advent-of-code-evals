"""Advent of Code 2026 Day 3: Foggy Forest."""

import sys

TREE_TO_BIT = str.maketrans("#.", "10")


def parse_grid(text: str) -> tuple[int, int, int]:
    """Pack the map into one integer with a bit set for each tree.

    The tree at (row, col) is bit row * stride + col. Each row is followed by
    `size` zero bits of padding, so shifting the grid by a column offset of
    up to `size` lands on padding instead of wrapping into a neighbouring
    row, and shifting past the last row lands on zeros.

    Args:
        text: The puzzle input, one row of '#' and '.' per line.

    Returns:
        A tuple of the packed grid, the row stride in bits, and the largest
        square span that fits in the map.
    """
    rows = text.split()
    size = min(len(rows), len(rows[0]))
    stride = len(rows[0]) + size
    padding = "0" * size
    bits = "".join(row.translate(TREE_TO_BIT) + padding for row in rows)
    return int(bits[::-1], 2), stride, size


def count_squares(grid: int, stride: int, dr: int, dc: int) -> int:
    """Count squares with corners p, p + v, p + w, and p + v + w.

    Here v = (dr, dc) and w = (dc, -dr) is v rotated by 90 degrees. Bit p of
    `sides` is set when trees sit at both p and p + v, so ANDing `sides`
    with itself shifted by w checks all four corners for every anchor p in
    one big-integer operation.

    Args:
        grid: The packed grid from `parse_grid`.
        stride: The row stride in bits from `parse_grid`.
        dr: The row component of the side vector.
        dc: The column component of the side vector.

    Returns:
        The number of squares with this side vector.
    """
    sides = grid & (grid >> (dr * stride + dc))
    return (sides & (sides >> (dc * stride - dr))).bit_count()


def part_one(text: str) -> int:
    """Count grid-aligned squares whose four corners are all trees."""
    grid, stride, size = parse_grid(text)
    return sum(count_squares(grid, stride, 0, dc) for dc in range(1, size))


def part_two(text: str) -> int:
    """Count squares at any rotation whose four corners are all trees.

    Walking a square's sides in a fixed rotational order gives four vectors,
    each the previous one rotated by 90 degrees, and exactly one of them has
    dc >= 1 and dr >= 0. Enumerating only those vectors counts each square
    once, and its bounding box spans dr + dc rows and columns.
    """
    grid, stride, size = parse_grid(text)
    return sum(
        count_squares(grid, stride, dr, dc)
        for dc in range(1, size)
        for dr in range(size - dc)
    )


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
