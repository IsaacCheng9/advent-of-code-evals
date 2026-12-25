"""Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path
from typing import NamedTuple

_TREE_TO_BIT = str.maketrans("#.", "10")


class _TreeGrid(NamedTuple):
    """Bitmask representation of the tree map.

    Each row mask stores column 0 in the most significant bit (bit
    ``width - 1``) and column ``width - 1`` in bit 0. Under this MSB-first
    layout, shifting a row mask right by ``k`` aligns column ``c - k`` onto
    column ``c`` and fills columns ``0`` through ``k - 1`` with zeros, so
    left-edge bounds are enforced automatically without extra masking.
    """

    row_masks: list[int]
    width: int

    @property
    def max_span(self) -> int:
        """Return the largest possible bounding-box side length of a square."""
        return min(len(self.row_masks), self.width) - 1


def _parse_grid(text: str) -> _TreeGrid:
    """Parse raw grid text into per-row bitmasks and grid width.

    Args:
        text: Raw puzzle input containing '#' trees and '.' ground.

    Returns:
        A ``_TreeGrid`` with one MSB-first bitmask per non-empty row.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return _TreeGrid(row_masks=[], width=0)

    width = max(len(line) for line in lines)
    row_masks = [
        int(line.ljust(width, ".").translate(_TREE_TO_BIT), 2) for line in lines
    ]
    return _TreeGrid(row_masks=row_masks, width=width)


def _count_axis_aligned_squares(grid: _TreeGrid) -> int:
    """Count axis-aligned squares with trees at all four corners.

    For each side length ``side``, pairs of rows separated by ``side`` are
    ANDed to locate columns with trees at both top and bottom corners;
    shifting that mask right by ``side`` aligns left and right vertical edges
    to complete each square.

    Args:
        grid: Parsed bitmask representation of the tree map.

    Returns:
        The number of axis-aligned squares formed by four trees.
    """
    row_masks = grid.row_masks
    total = 0

    for side in range(1, grid.max_span + 1):
        for top, bottom in zip(row_masks, row_masks[side:]):
            vertical_edges = top & bottom
            if vertical_edges:
                total += (vertical_edges & (vertical_edges >> side)).bit_count()

    return total


def _count_rotated_squares(grid: _TreeGrid) -> int:
    """Count strictly rotated (non-axis-aligned) squares formed by four trees.

    Every rotated lattice square has a unique edge vector
    ``(row_step, col_step)`` with ``row_step >= 1`` and ``col_step >= 1`` from
    its topmost corner ``(row, col - col_step)`` to its rightmost corner
    ``(row + row_step, col)``. Its remaining corners lie at
    ``(row + col_step, col - span)`` (leftmost) and
    ``(row + span, col - row_step)`` (bottommost), where
    ``span = row_step + col_step``.

    Args:
        grid: Parsed bitmask representation of the tree map.

    Returns:
        The number of rotated squares formed by four trees.
    """
    row_masks = grid.row_masks
    height = len(row_masks)
    max_span = grid.max_span
    total = 0

    for row_step in range(1, max_span):
        for col_step in range(1, max_span - row_step + 1):
            span = row_step + col_step
            for row in range(height - span):
                top_right_edge = row_masks[row + row_step] & (
                    row_masks[row] >> col_step
                )
                if top_right_edge:
                    bottom_left_edge = (row_masks[row + span] >> row_step) & (
                        row_masks[row + col_step] >> span
                    )
                    total += (top_right_edge & bottom_left_edge).bit_count()

    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares formed by four trees at their corners.

    Args:
        text: Raw puzzle input grid.

    Returns:
        The total number of axis-aligned squares with '#' at all four corners.
    """
    return _count_axis_aligned_squares(_parse_grid(text))


def part_two(text: str) -> int:
    """Count squares at any rotation formed by four trees at their corners.

    Args:
        text: Raw puzzle input grid.

    Returns:
        The total number of axis-aligned or rotated squares with '#' at all
        four corners.
    """
    grid = _parse_grid(text)
    return _count_axis_aligned_squares(grid) + _count_rotated_squares(grid)


def main() -> None:
    """Read the puzzle input and print answers for both parts."""
    input_path = Path(__file__).resolve().with_name("input.txt")
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
