"""Advent of Code 2026 Day 3: Foggy Forest."""

import sys
from pathlib import Path
from typing import NamedTuple

_BIT_TRANS = str.maketrans("#.", "10")


class _RotatedBoards(NamedTuple):
    """Bitboards aligned for rotated-square queries and per-anchor shifts."""

    grid: int
    rot90: int
    diags: tuple[int, int]
    anchors: list[tuple[int, int, int, int, int]]


def _parse_grid(text: str) -> tuple[list[str], int, int]:
    """Extract non-empty stripped grid lines and their bounding dimensions.

    Args:
        text: Raw puzzle input containing '#' and '.' grid lines.

    Returns:
        A tuple (lines, rows, cols) with non-empty lines, row count, and
        maximum row length.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return [], 0, 0
    return lines, len(lines), max(len(line) for line in lines)


def _find_trees(lines: list[str]) -> list[tuple[int, int]]:
    """Collect (row, col) coordinates of all '#' trees in the grid.

    Args:
        lines: Non-empty grid lines.

    Returns:
        List of (row, col) positions containing '#'.
    """
    trees: list[tuple[int, int]] = []
    for r, line in enumerate(lines):
        c = line.find("#")
        while c != -1:
            trees.append((r, c))
            c = line.find("#", c + 1)
    return trees


def _pack_bitboard(masks: list[int], stride: int) -> int:
    """Pack per-row bitmasks into one integer bitboard with fixed row stride.

    Row r occupies bits [r * stride, (r + 1) * stride).

    Args:
        masks: Per-row bitmasks with each bit index strictly less than stride.
        stride: Bit spacing between consecutive rows.

    Returns:
        A single integer containing all rows packed at the given stride.
    """
    board = 0
    for mask in reversed(masks):
        board = (board << stride) | mask
    return board


def _build_rotated_boards(
    trees: list[tuple[int, int]],
    rows: int,
    cols: int,
    stride: int,
) -> _RotatedBoards:
    """Build original, 90-degree rotated, and parity-split diagonal bitboards.

    Transform each tree so that from any anchor A = (r, c), the other three
    corners of a square with edge vector (a, b) (a >= 0, b >= 1) all lie at
    the same bit offset a * stride + b:
    - grid[r, c] holds B = (r + a, c + b).
    - rot90[C - 1 - c, r] holds D = (r + b, c - a).
    - diags[(r + c) & 1][dx, dy] holds C = (r + a + b, c + b - a).

    Args:
        trees: Coordinates of all trees in the grid.
        rows: Number of grid rows.
        cols: Maximum grid width.
        stride: Common row stride, max(rows, cols).

    Returns:
        Packed bitboards and precomputed shift tuples for valid anchors.
    """
    half_cols = cols // 2
    last_col = cols - 1
    row_masks = [0] * rows
    rot_masks = [0] * cols
    diag_rows = (rows - 1) // 2 + half_cols + 1
    diag_masks = ([0] * diag_rows, [0] * diag_rows)
    anchors: list[tuple[int, int, int, int, int]] = []

    for r, c in trees:
        row_masks[r] |= 1 << c
        rot_masks[last_col - c] |= 1 << r
        parity = (r + c) & 1
        dx = ((r - c - parity) >> 1) + half_cols
        dy = (r + c - parity) >> 1
        diag_masks[parity][dx] |= 1 << dy
        # Exclude the bottom row and rightmost column since b >= 1 requires
        # room both below and to the right of anchor A.
        if r < rows - 1 and c < last_col:
            anchors.append(
                (
                    r * stride + c,
                    (last_col - c) * stride + r,
                    dx * stride + dy,
                    parity,
                    min(cols - c, rows - r),
                )
            )

    return _RotatedBoards(
        grid=_pack_bitboard(row_masks, stride),
        rot90=_pack_bitboard(rot_masks, stride),
        diags=(
            _pack_bitboard(diag_masks[0], stride),
            _pack_bitboard(diag_masks[1], stride),
        ),
        anchors=anchors,
    )


def _build_column_masks(max_span: int, stride: int) -> list[int]:
    """Build bitmasks enabling columns 1..k-1 across rows 0..max_span-2.

    For each bound k in 0..max_span, valid_masks[k] sets bits 1 through k - 1
    in every row a < max_span - 1. Masking with k = min(cols - c, rows - r)
    both enforces b >= 1 and prevents horizontal wrap-around in all three
    aligned bitboards.

    Args:
        max_span: Smaller grid dimension, min(rows, cols).
        stride: Row stride used to pack the bitboards.

    Returns:
        A list of length max_span + 1 mapping each bound k to its bitmask.
    """
    row_starts = 0
    for _ in range(max_span - 1):
        row_starts = (row_starts << stride) | 1

    valid_masks = [0] * (max_span + 1)
    mask = 0
    col_one = row_starts << 1
    for k in range(2, max_span + 1):
        mask = (mask << 1) | col_one
        valid_masks[k] = mask
    return valid_masks


def part_one(text: str) -> int:
    """Count grid-aligned squares whose four corners are all trees.

    Pack the grid (rotated 180 degrees, which preserves squares) into a single
    integer bitboard with max_side - 1 zero padding bits between rows so shifts
    by any valid side length cannot wrap across rows. For each side length,
    intersect vertically aligned tree pairs and shift horizontally to count
    matching four-corner squares. Runs in O(min(R, C) * R * C / w) word ops.

    Args:
        text: Raw puzzle input map.

    Returns:
        Total number of grid-aligned squares formed by four trees.
    """
    lines, rows, cols = _parse_grid(text)
    max_side = min(rows, cols)
    if max_side <= 1:
        return 0

    stride = cols + max_side - 1
    row_gap = "0" * (max_side - 1)
    grid = int(
        row_gap.join(line.ljust(cols, ".").translate(_BIT_TRANS) for line in lines),
        2,
    )

    total = 0
    for side in range(1, max_side):
        vertical_pairs = grid & (grid >> (side * stride))
        if vertical_pairs:
            total += (vertical_pairs & (vertical_pairs >> side)).bit_count()

    return total


def part_two(text: str) -> int:
    """Count squares at any rotation whose four corners are all trees.

    Every lattice square has a unique lexicographically smallest corner
    A = (r, c) and adjacent edge vector (a, b) with a >= 0 and b >= 1. Align
    the grid, its 90-degree rotation, and its parity-split 45-degree diagonal
    bitboards at each anchor A so all three remaining corners share the same
    bit offset a * stride + b, then intersect with a wrap-preventing column
    mask to count every square anchored at A in one popcount. Runs in
    O(N * R * C / w) word ops for N trees.

    Args:
        text: Raw puzzle input map.

    Returns:
        Total number of axis-aligned and rotated squares formed by four trees.
    """
    lines, rows, cols = _parse_grid(text)
    max_span = min(rows, cols)
    if max_span <= 1:
        return 0

    stride = max(rows, cols)
    grid, rot90, diags, anchors = _build_rotated_boards(
        _find_trees(lines), rows, cols, stride
    )
    valid_masks = _build_column_masks(max_span, stride)

    return sum(
        (
            (grid >> grid_shift)
            & (rot90 >> rot_shift)
            & (diags[parity] >> diag_shift)
            & valid_masks[max_b]
        ).bit_count()
        for grid_shift, rot_shift, diag_shift, parity, max_b in anchors
    )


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
