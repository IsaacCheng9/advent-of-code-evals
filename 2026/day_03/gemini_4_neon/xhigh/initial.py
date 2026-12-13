"""Advent of Code 2026 Day 3: Foggy Forest."""

import sys
from pathlib import Path


def _parse_row_masks(text: str) -> tuple[list[int], int]:
    """Parse a forest grid into per-row bitmasks and maximum width.

    Bit ``c`` of ``masks[r]`` is set when ``(r, c)`` contains a tree (``#``).

    Args:
        text: Raw puzzle input containing ``#`` and ``.`` grid lines.

    Returns:
        A tuple ``(masks, width)`` of per-row integer bitmasks and the longest
        row length.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return [], 0

    masks = [
        int("".join("1" if ch == "#" else "0" for ch in reversed(line)), 2)
        for line in lines
    ]
    width = max(len(line) for line in lines)
    return masks, width


def part_one(text: str) -> int | str:
    """Count grid-aligned squares whose four corners are all trees.

    For each side length ``d`` and top row ``r``, intersect the bitmasks of
    rows ``r`` and ``r + d`` to find columns with trees on both rows, then
    intersect that mask with itself shifted right by ``d`` to count pairs of
    such columns exactly ``d`` apart. Runs in O(R * min(R, C) * (C / w)) time.

    Args:
        text: Raw puzzle input map.

    Returns:
        Total number of grid-aligned squares formed by four trees.
    """
    masks, width = _parse_row_masks(text)
    num_rows = len(masks)
    max_side = min(num_rows, width)

    total = 0
    for side in range(1, max_side):
        for row in range(num_rows - side):
            shared_cols = masks[row] & masks[row + side]
            if shared_cols:
                total += (shared_cols & (shared_cols >> side)).bit_count()

    return total


def part_two(text: str) -> int | str:
    """Count squares at any rotation whose four corners are all trees.

    Every lattice square has a unique lexicographically smallest corner
    ``A = (r, c)`` (minimum row, tie-broken by minimum column) and a unique
    adjacent edge vector ``(a, b)`` with ``a >= 0`` and ``b > 0`` to
    ``B = (r + a, c + b)``. Rotating ``(a, b)`` by 90 degrees gives
    ``D = (r + b, c - a)`` and ``C = (r + a + b, c + b - a)``. Aligning all
    four corners to the leftmost column ``k = c - a`` with ``span = a + b``
    reduces the check to non-negative right shifts on the row bitmasks. Runs
    in O(R * min(R, C)^2 * (C / w)) time.

    Args:
        text: Raw puzzle input map.

    Returns:
        Total number of axis-aligned and rotated squares formed by four trees.
    """
    masks, width = _parse_row_masks(text)
    num_rows = len(masks)
    max_span = min(num_rows, width)

    total = 0
    for span in range(1, max_span):
        row_limit = num_rows - span
        for a in range(span):
            b = span - a
            for row in range(row_limit):
                shared = masks[row + b] & (masks[row + a] >> span)
                if shared:
                    shared &= masks[row] >> a
                    if shared:
                        total += (shared & (masks[row + span] >> b)).bit_count()

    return total


def main() -> None:
    """Run Part 1 and Part 2 against the puzzle input file."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
