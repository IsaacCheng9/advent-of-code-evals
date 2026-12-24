"""Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path

_TREE_TO_BIT = str.maketrans("#.", "10")


def _parse_grid(text: str) -> tuple[int, int, int]:
    """Pack the tree map into a single row-padded bitset.

    Append ``max_span`` zero guard bits after each row (``stride = width +
    max_span``), where ``max_span = min(height, width) - 1``. Because no square
    edge shifts horizontally by more than ``max_span`` columns, any bit that
    crosses a row boundary lands in the zero guard zone and is cleared by
    bitwise AND without explicit column masks.

    Args:
        text: Raw puzzle input containing '#' trees and '.' ground.

    Returns:
        A tuple of (grid, stride, max_span) where grid is the packed bitset,
        stride is the bit distance between adjacent rows, and max_span is the
        largest bounding-box span of a square that fits in the grid.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return 0, 0, 0

    height = len(lines)
    width = max(len(line) for line in lines)
    max_span = min(height, width) - 1
    stride = width + max_span
    guard = "0" * max_span
    bits = "".join(
        line.ljust(width, ".").translate(_TREE_TO_BIT) + guard for line in lines
    )
    return int(bits, 2), stride, max_span


def _count_axis_aligned(grid: int, stride: int, max_span: int) -> int:
    """Count axis-aligned squares in a packed 2D tree bitset.

    Args:
        grid: Row-padded 2D tree bitset.
        stride: Bit distance between adjacent rows.
        max_span: Maximum square side length supported by the grid.

    Returns:
        The number of axis-aligned squares with '#' at all four corners.
    """
    total = 0
    for side in range(1, max_span + 1):
        # Match vertical edges of length side, then pair edges spaced side
        # columns apart.
        if edge := grid & (grid >> (side * stride)):
            total += (edge & (edge >> side)).bit_count()
    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares formed by four trees at their corners.

    Args:
        text: Raw puzzle input grid.

    Returns:
        The total number of axis-aligned squares with '#' at all four corners.
    """
    grid, stride, max_span = _parse_grid(text)
    return _count_axis_aligned(grid, stride, max_span)


def part_two(text: str) -> int:
    """Count squares at any rotation formed by four trees at their corners.

    Every lattice square has a unique canonical edge vector (a, b) with a >= 1,
    b >= 0, and a + b <= max_span. Axis-aligned squares have b = 0; rotated
    squares have a >= 1 and b >= 1. Grouping rotated pairs by major = max(a, b)
    and minor = min(a, b) applies the larger bit shift first, shrinking the
    intermediate edge bitset before matching the perpendicular edge.

    Args:
        text: Raw puzzle input grid.

    Returns:
        The total number of squares (axis-aligned or rotated) with '#' at all
        four corners.
    """
    grid, stride, max_span = _parse_grid(text)
    total = _count_axis_aligned(grid, stride, max_span)

    for major in range(1, max_span):
        major_stride = major * stride
        limit = min(major, max_span - major)
        minor_stride = stride
        for minor in range(1, limit + 1):
            # Pair edge (major, minor) with perpendicular edge (minor, -major).
            if edge := grid & (grid >> (major_stride + minor)):
                total += (edge & (edge >> (minor_stride - major))).bit_count()
            # Mirror tilt: pair (major, -minor) with (minor, major).
            if minor < major and (edge := grid & (grid >> (major_stride - minor))):
                total += (edge & (edge >> (minor_stride + major))).bit_count()
            minor_stride += stride

    return total


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
