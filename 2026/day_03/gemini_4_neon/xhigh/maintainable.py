"""Advent of Code 2026 Day 3: Foggy Forest."""

import sys
from dataclasses import dataclass
from pathlib import Path

TREE = "#"


@dataclass(frozen=True, slots=True)
class ForestGrid:
    """Forest grid encoded as per-row tree bitmasks.

    Bit ``col`` of ``row_masks[row]`` is set when ``(row, col)`` contains a
    tree (``#``).
    """

    row_masks: tuple[int, ...]
    width: int

    @property
    def height(self) -> int:
        """Return the number of rows in the grid."""
        return len(self.row_masks)


def _encode_row(line: str) -> int:
    """Encode a grid row as a bitmask with bit ``col`` set for each tree."""
    mask = 0
    for col, cell in enumerate(line):
        if cell == TREE:
            mask |= 1 << col
    return mask


def _parse_forest(text: str) -> ForestGrid:
    """Parse raw puzzle input into a bitmask-encoded forest grid.

    Blank lines are ignored and leading/trailing whitespace on each line is
    stripped.

    Args:
        text: Raw puzzle input containing ``#`` (tree) and ``.`` (ground).

    Returns:
        A ``ForestGrid`` holding per-row tree bitmasks and maximum row width.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return ForestGrid(row_masks=(), width=0)

    row_masks = tuple(_encode_row(line) for line in lines)
    width = max(len(line) for line in lines)
    return ForestGrid(row_masks=row_masks, width=width)


def _count_squares_for_orientation(
    row_masks: tuple[int, ...],
    span: int,
    offset: int,
) -> int:
    """Count squares inscribed in ``span x span`` boxes at one orientation.

    Every lattice square fits tightly inside a unique axis-aligned bounding
    square of side length ``span >= 1``. Moving ``offset`` steps clockwise from
    each bounding-box corner (``0 <= offset < span``,
    ``complement = span - offset``) places the four corners for top-left
    ``(row, col)`` at:

    - top: ``(row, col + offset)``
    - right: ``(row + offset, col + span)``
    - bottom: ``(row + span, col + complement)``
    - left: ``(row + complement, col)``

    Right-shifting each corner's row mask by its column delta aligns all four
    corners to bit ``col``, so their bitwise AND counts every valid column
    simultaneously. ``offset == 0`` selects axis-aligned squares.

    Args:
        row_masks: Per-row tree bitmasks where bit ``col`` marks a tree.
        span: Side length of the axis-aligned bounding square (``>= 1``).
        offset: Clockwise corner offset along each bounding-box edge
            (``0 <= offset < span``).

    Returns:
        Number of squares matching ``(span, offset)`` across all rows.
    """
    complement = span - offset
    total = 0

    for row in range(len(row_masks) - span):
        top = row_masks[row] >> offset
        right = row_masks[row + offset] >> span
        bottom = row_masks[row + span] >> complement
        left = row_masks[row + complement]
        total += (top & right & bottom & left).bit_count()

    return total


def _count_squares(grid: ForestGrid, *, include_rotated: bool) -> int:
    """Count tree squares across all valid bounding-box spans.

    Runs in O(R * min(R, C) * (C / w)) time when ``include_rotated`` is False
    and O(R * min(R, C)^2 * (C / w)) time when True, where ``w`` is the machine
    word size.

    Args:
        grid: Bitmask-encoded forest grid.
        include_rotated: Whether to include non-axis-aligned rotations.

    Returns:
        Total number of squares whose four corners all contain trees.
    """
    max_span = min(grid.height, grid.width) - 1
    total = 0

    for span in range(1, max_span + 1):
        offsets = range(span) if include_rotated else (0,)
        for offset in offsets:
            total += _count_squares_for_orientation(
                grid.row_masks,
                span,
                offset,
            )

    return total


def part_one(text: str) -> int:
    """Count grid-aligned squares whose four corners are all trees.

    Args:
        text: Raw puzzle input map.

    Returns:
        Total number of grid-aligned squares formed by four trees.
    """
    return _count_squares(_parse_forest(text), include_rotated=False)


def part_two(text: str) -> int:
    """Count squares at any rotation whose four corners are all trees.

    Args:
        text: Raw puzzle input map.

    Returns:
        Total number of grid-aligned and rotated squares formed by four trees.
    """
    return _count_squares(_parse_forest(text), include_rotated=True)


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
