"""Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path

TREE = "#"


def _parse_row_masks(text: str) -> tuple[list[int], int]:
    """Parse grid lines into per-row tree bitmasks and grid width.

    Bit col of row_masks[row] is 1 if (row, col) contains a tree ('#').

    Args:
        text: Raw puzzle input containing '#' trees and '.' ground.

    Returns:
        A (row_masks, width) tuple where row_masks holds one bitmask per
        non-empty line and width is the maximum line length.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return [], 0

    width = max(len(line) for line in lines)
    row_masks = [
        sum(1 << col for col, cell in enumerate(line) if cell == TREE) for line in lines
    ]
    return row_masks, width


def _count_squares_for_vector(row_masks: list[int], dr: int, dc: int) -> int:
    """Count squares with canonical clockwise edge vector (dr, dc).

    Each square fits inside a bounding box of side span = dr + dc anchored at
    top-left (row, col), with corners at:
      - top:    (row,        col + dr)
      - right:  (row + dr,   col + span)
      - bottom: (row + span, col + dc)
      - left:   (row + dc,   col)

    Because bit col represents column col, shifting a row mask right by k
    aligns column col + k onto bit col so bitwise AND tests all columns at
    once.

    Args:
        row_masks: Per-row tree bitmasks (bit col is 1 if (row, col) is '#').
        dr: Non-negative row step of the top-to-right edge.
        dc: Positive column step of the top-to-right edge.

    Returns:
        Number of squares in the grid matching edge vector (dr, dc).
    """
    span = dr + dc
    total = 0

    for row in range(len(row_masks) - span):
        # Intersect the left and top corners first to skip empty rows quickly.
        left_and_top = row_masks[row + dc] & (row_masks[row] >> dr)
        if not left_and_top:
            continue

        right_and_bottom = (row_masks[row + dr] >> span) & (row_masks[row + span] >> dc)
        total += (left_and_top & right_and_bottom).bit_count()

    return total


def _count_squares(text: str, *, include_rotated: bool) -> int:
    """Count squares formed by four trees at their corners.

    Every lattice square has a unique clockwise edge vector (dr, dc) with
    dr >= 0 and dc > 0; axis-aligned squares correspond to dr == 0.

    Args:
        text: Raw puzzle input grid.
        include_rotated: Whether to include rotated squares (dr > 0).

    Returns:
        Total number of qualifying squares in the grid.
    """
    row_masks, width = _parse_row_masks(text)
    max_span = min(len(row_masks), width) - 1
    if max_span < 1:
        return 0

    total = 0
    for dc in range(1, max_span + 1):
        max_dr = max_span - dc if include_rotated else 0
        for dr in range(max_dr + 1):
            total += _count_squares_for_vector(row_masks, dr, dc)
    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares formed by four trees at their corners.

    Args:
        text: Raw puzzle input grid.

    Returns:
        Total number of axis-aligned squares with '#' at all four corners.
    """
    return _count_squares(text, include_rotated=False)


def part_two(text: str) -> int:
    """Count squares at any rotation formed by four trees at their corners.

    Args:
        text: Raw puzzle input grid.

    Returns:
        Total number of axis-aligned or rotated squares with '#' at all four
        corners.
    """
    return _count_squares(text, include_rotated=True)


def main() -> None:
    """Solve Day 3 using the puzzle input and print both answers."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
