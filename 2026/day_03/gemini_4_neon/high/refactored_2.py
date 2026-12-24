"""Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path

_TREE_TO_BIT = str.maketrans("#.", "10")


def _parse_grid(text: str) -> tuple[int, int, int]:
    """Pack the tree grid into a single contiguous integer bitboard.

    Args:
        text: Raw puzzle input containing '#' trees and '.' ground.

    Returns:
        A tuple of (grid, height, width), where ``grid`` packs every row
        contiguously without inter-row padding.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return 0, 0, 0
    height = len(lines)
    width = max(len(line) for line in lines)
    bits = "".join(line.ljust(width, ".").translate(_TREE_TO_BIT) for line in lines)
    return int(bits, 2), height, width


def _initial_column_mask(height: int, width: int) -> tuple[int, int]:
    """Return the full-grid mask and the leftmost-column bit mask.

    Repeatedly clearing ``row_bit`` from ``col_mask`` and shifting ``row_bit``
    right by 1 yields, at step ``span``, a mask with 1-bits in columns
    ``[0, width - 1 - span]`` of every row.

    Args:
        height: Number of rows in the grid.
        width: Number of columns in the grid.

    Returns:
        A tuple of (all_ones_mask, leftmost_column_mask).
    """
    all_ones = (1 << (height * width)) - 1
    row_bit = int(("1" + "0" * (width - 1)) * height, 2)
    return all_ones, row_bit


def _count_squares(text: str, *, include_rotated: bool) -> int:
    """Count squares with '#' trees at all four corners.

    Each lattice square has a unique canonical edge vector (a, b) with a > 0,
    b >= 0, and bounding-box span a + b <= max_span. For rotated squares
    (a >= 1, b >= 1), anchoring at corner (r, c) requires
    a <= c <= width - 1 - b so no corner wraps across row boundaries in the
    unpadded bitboard; shifting candidate anchors right by ``a`` maps valid
    columns into [0, width - 1 - span] and all invalid columns into the zeroed
    band of ``col_mask``.

    Args:
        text: Raw puzzle input grid.
        include_rotated: Whether to count rotated squares in addition to
            axis-aligned squares.

    Returns:
        The total number of matching squares.
    """
    grid, height, width = _parse_grid(text)
    max_span = min(height, width) - 1
    if max_span <= 0:
        return 0

    col_mask, row_bit = _initial_column_mask(height, width)
    total = 0

    for span in range(1, max_span + 1):
        col_mask ^= row_bit
        row_bit >>= 1

        # Axis-aligned squares (a = span, b = 0).
        vertical = grid & (grid >> (span * width))
        if vertical:
            total += (vertical & (vertical >> span) & col_mask).bit_count()

        if not include_rotated:
            continue

        # Rotated squares (a + b = span, with a >= 1 and b >= 1). Apply the
        # larger shift first to shrink the intermediate bitboard.
        for a in range(1, span):
            b = span - a
            shift_1 = a * width + b
            shift_2 = b * width - a
            if shift_1 < shift_2:
                shift_1, shift_2 = shift_2, shift_1
            edges = grid & (grid >> shift_1)
            if edges:
                candidates = edges & (edges >> shift_2)
                if candidates:
                    total += ((candidates >> a) & col_mask).bit_count()

    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares formed by four trees at their corners.

    Args:
        text: Raw puzzle input grid.

    Returns:
        The total number of axis-aligned squares with '#' at all four corners.
    """
    return _count_squares(text, include_rotated=False)


def part_two(text: str) -> int:
    """Count squares at any rotation formed by four trees at their corners.

    Args:
        text: Raw puzzle input grid.

    Returns:
        The total number of squares (axis-aligned or rotated) with '#' at all
        four corners.
    """
    return _count_squares(text, include_rotated=True)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
