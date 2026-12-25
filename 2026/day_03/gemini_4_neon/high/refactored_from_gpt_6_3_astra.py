"""Solve Advent of Code 2026 Day 3, Foggy Forest."""

import sys

_TREE_BITS = str.maketrans(".#", "01")


def _parse_grid(text: str) -> tuple[int, int, int]:
    """Pack the forest map into a row-major bitset without padding.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        A tuple ``(trees, height, width)``, where bit
        ``(height - 1 - r) * width + (width - 1 - c)`` of ``trees`` is 1
        iff cell ``(r, c)`` contains a tree.
    """
    rows = [line.strip() for line in text.splitlines() if line.strip()]
    if not rows:
        return 0, 0, 0
    height = len(rows)
    width = len(rows[0])
    trees = int("".join(rows).translate(_TREE_BITS), 2)
    return trees, height, width


def _count_squares(text: str, *, allow_rotated: bool) -> int:
    """Count squares with a tree at every corner.

    Each square is uniquely identified by its clockwise edge vector
    ``(dy, dx)`` with ``dx >= 1`` and ``dy >= 0``, whose bounding box
    spans ``dx + dy`` steps along each axis. Packing rows without padding
    halves the bitset size relative to padded rows; masking valid bottom
    corner positions after the shifts discards any cross-row wrap-around.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.
        allow_rotated: Whether to include rotated squares (``dy > 0``).

    Returns:
        The number of matching squares.
    """
    trees, height, width = _parse_grid(text)
    max_span = min(height, width)
    if not trees or max_span < 2:
        return 0

    # Set bit 0 of every row; shifting right by width drops the top row.
    row_lsb = ((1 << (height * width)) - 1) // ((1 << width) - 1)
    total = 0

    for span in range(1, max_span):
        row_lsb >>= width
        # Keep the lowest (width - span) bits in the bottom (height - span)
        # rows.
        span_mask = (row_lsb << (width - span)) - row_lsb
        dy_limit = span if allow_rotated else 1

        for dy in range(dy_limit):
            dx = span - dy
            # Compute shifts from the bottom corner P2 to corners P1 and P3.
            s1 = dx * width - dy
            s2 = dy * width + dx
            # Apply the larger shift first to shrink the intermediate bitset.
            if s2 > s1:
                s1, s2 = s2, s1

            edges = trees & (trees >> s1)
            if squares := edges & (edges >> s2):
                # Keep valid P2 columns (dx <= c <= width - 1 - dy), which
                # sit at bit offsets [dy, width - dx) in each bottom row.
                total += ((squares >> dy) & span_mask).bit_count()

    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at every corner.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of grid-aligned squares of all side lengths.
    """
    return _count_squares(text, allow_rotated=False)


def part_two(text: str) -> int:
    """Count squares at any rotation with a tree at every corner.

    Args:
        text: The forest map, with '#' for trees and '.' for ground.

    Returns:
        The number of distinct squares, including grid-aligned ones.
    """
    return _count_squares(text, allow_rotated=True)


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
