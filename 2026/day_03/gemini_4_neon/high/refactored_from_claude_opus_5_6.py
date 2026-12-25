"""Solve Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path

_TREE_BITS = str.maketrans("#.", "10")


def _parse_grid(text: str) -> tuple[int, int, int]:
    """Pack the forest map into a single row-padded bitmask.

    Pad each row with `max_span` zero bits so shifting by any valid square
    side vector cannot carry or borrow across row boundaries.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        A `(grid, stride, max_span)` tuple containing the packed bitmask,
        the bit stride between adjacent rows, and the maximum side span of
        any square that fits in the map.
    """
    lines = text.split()
    if not lines:
        return 0, 0, 0
    height = len(lines)
    width = len(lines[0])
    max_span = min(height, width) - 1
    stride = width + max_span
    padded = ("0" * max_span).join(lines).translate(_TREE_BITS)
    return int(padded, 2), stride, max_span


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at all four corners.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The number of grid-aligned squares of any size in the map.
    """
    grid, stride, max_span = _parse_grid(text)
    total = 0
    for side in range(1, max_span + 1):
        # Match vertical edges first so the larger shift shrinks the mask.
        vertical_edges = grid & (grid >> (side * stride))
        if vertical_edges:
            total += (vertical_edges & (vertical_edges >> side)).bit_count()
    return total


def part_two(text: str) -> int:
    """Count squares at any rotation with a tree at all four corners.

    Anchor each square at its bottom-most corner (breaking ties by the
    right-most corner). Its two incident sides then point up-left by
    `(dr, dc)` and up-right by `(dc, -dr)` with `dr >= 0`, `dc >= 1`, and
    `dr + dc <= max_span`, counting every square once.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The number of squares of any size and rotation in the map.
    """
    grid, stride, max_span = _parse_grid(text)
    total = 0
    for dr in range(max_span):
        dr_offset = dr * stride
        for dc in range(1, max_span - dr + 1):
            # Shift by the larger offset first to shrink the intermediate mask.
            shift_a = dr_offset + dc
            shift_b = dc * stride - dr
            if shift_b > shift_a:
                shift_a, shift_b = shift_b, shift_a
            edges = grid & (grid >> shift_a)
            if edges:
                total += (edges & (edges >> shift_b)).bit_count()
    return total


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parent / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
