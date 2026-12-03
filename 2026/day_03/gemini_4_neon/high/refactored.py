"""Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path

_TREE_TO_BIT = str.maketrans("#.", "10")


def _parse_grid(text: str) -> tuple[int, int, int]:
    """Pack the tree grid into a single flat bitboard integer.

    Rows are concatenated without padding in big-endian bit order, so cell
    (r, c) sits at bit (height - 1 - r) * width + (width - 1 - c). This is a
    180-degree rotation of the grid and preserves all square counts.

    Args:
        text: Raw puzzle input containing '#' trees and '.' ground.

    Returns:
        A tuple of (bitboard, height, width). Returns (0, 0, 0) for empty
        input.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return 0, 0, 0

    height = len(lines)
    width = max(len(line) for line in lines)
    flat = "".join(line.ljust(width, ".") for line in lines)
    return int(flat.translate(_TREE_TO_BIT), 2), height, width


def _row_start_mask(height: int, width: int) -> tuple[int, int]:
    """Build masks for row-start columns and the full grid.

    Uses repeated doubling to set bit r * width for every row r in
    range(height) in O(log height) big-integer shifts.

    Args:
        height: Number of rows in the grid.
        width: Number of columns in the grid.

    Returns:
        A tuple of (row_starts, full_grid), where row_starts has bit r * width
        set for each row and full_grid has all height * width bits set.
    """
    row_starts = 1
    rows = 1
    while rows < height:
        row_starts |= row_starts << (rows * width)
        rows <<= 1

    full_grid = (1 << (height * width)) - 1
    return row_starts & full_grid, full_grid


def _build_span_masks(height: int, width: int, max_span: int) -> list[int]:
    """Precompute valid-column bitmasks for each bounding-box span.

    For a given span s, masks[s] has 1s in columns [0, width - s) of every row
    and 0s in the remaining s columns, filtering out candidates that wrapped
    across row boundaries on the unpadded bitboard.

    Args:
        height: Number of rows in the grid.
        width: Number of columns in the grid.
        max_span: Largest bounding-box span min(height, width) - 1.

    Returns:
        A list of bitmasks indexed by span in 0..max_span.
    """
    row_starts, mask = _row_start_mask(height, width)
    masks = [mask]
    for span in range(1, max_span + 1):
        mask ^= row_starts << (width - span)
        masks.append(mask)
    return masks


def part_one(text: str) -> int:
    """Count grid-aligned squares formed by four trees at their corners.

    Args:
        text: Raw puzzle input grid.

    Returns:
        The total number of axis-aligned squares with '#' at all four corners.
    """
    grid, height, width = _parse_grid(text)
    max_side = min(height, width) - 1
    if max_side <= 0:
        return 0

    row_starts, valid_cols = _row_start_mask(height, width)
    total = 0

    for side in range(1, max_side + 1):
        # Clear column (width - side) so horizontal shifts cannot wrap rows.
        valid_cols ^= row_starts << (width - side)
        vertical_pairs = grid & (grid >> (side * width))
        if squares := vertical_pairs & (vertical_pairs >> side):
            total += (squares & valid_cols).bit_count()

    return total


def part_two(text: str) -> int:
    """Count squares at any rotation formed by four trees at their corners.

    Every lattice square corresponds uniquely to an edge vector (a, b) with
    a >= 1, b >= 0, and bounding-box span a + b <= min(height, width) - 1.
    Enumerating by major = max(a, b) and minor = min(a, b) pairs the longer
    vertical offset first so intermediate bitboards drop more rows, and a
    single post-mask per hit discards cross-row wrap-around candidates.

    Args:
        text: Raw puzzle input grid.

    Returns:
        The total number of squares (axis-aligned or rotated) with '#' at all
        four corners.
    """
    grid, height, width = _parse_grid(text)
    max_span = min(height, width) - 1
    if max_span <= 0:
        return 0

    span_masks = _build_span_masks(height, width, max_span)
    total = 0

    for major in range(1, max_span + 1):
        major_row = major * width

        # Count axis-aligned squares (minor = 0) of side length major.
        vertical_pairs = grid & (grid >> major_row)
        if squares := vertical_pairs & (vertical_pairs >> major):
            total += (squares & span_masks[major]).bit_count()

        # Count asymmetric rotated squares for both (major, minor) and
        # (minor, major) edge vectors.
        for minor in range(1, min(major - 1, max_span - major) + 1):
            minor_row = minor * width
            span = major + minor

            # Vector (a=major, b=minor): require col in [major, width - minor).
            edge = grid & (grid >> (major_row + minor))
            if squares := edge & (edge >> (minor_row - major)):
                total += ((squares >> major) & span_masks[span]).bit_count()

            # Vector (a=minor, b=major): require col in [minor, width - major).
            edge = grid & (grid >> (major_row - minor))
            if squares := edge & (edge >> (minor_row + major)):
                total += ((squares >> minor) & span_masks[span]).bit_count()

        # Count 45-degree rotated squares (minor = major).
        if 2 * major <= max_span:
            edge = grid & (grid >> (major_row + major))
            if squares := edge & (edge >> (major_row - major)):
                total += ((squares >> major) & span_masks[2 * major]).bit_count()

    return total


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
