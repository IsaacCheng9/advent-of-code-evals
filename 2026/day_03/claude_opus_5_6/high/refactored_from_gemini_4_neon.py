"""Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path
from typing import NamedTuple

_TREE_TO_BIT = str.maketrans("#.", "10")


class _Forest(NamedTuple):
    """Hold the whole map as one integer, with a set bit for each tree.

    Attributes:
        trees: Bitboard where the tree at (row, column) sets bit
            row * stride + column.
        stride: Number of bits per row, including padding.
        max_span: Largest side of a bounding box that fits in the map.
    """

    trees: int
    stride: int
    max_span: int


def _parse(text: str) -> _Forest:
    """Parse the map into a bitboard."""
    rows = text.split()
    width = max(map(len, rows), default=0)
    # Pad each row to double width so that a shifted tree can never wrap
    # around and line up with a tree in a neighbouring row.
    stride = 2 * width
    cells = "".join(row.ljust(stride, ".") for row in rows)
    # Reverse the cells because int() reads the most significant bit first.
    trees = int(cells[::-1].translate(_TREE_TO_BIT) or "0", 2)
    return _Forest(trees, stride, min(len(rows), width) - 1)


def _count_squares(forest: _Forest, right: int, down: int) -> int:
    """Count squares of one size and rotation across the whole map.

    Args:
        forest: Parsed map.
        right: Columns moved right along the square's top edge.
        down: Rows moved down along the square's top edge.

    Returns:
        The number of positions where all four corners are trees.
    """
    trees, stride, _ = forest
    # Mark the left end of every matching edge, then pair each edge with its
    # parallel copy along the perpendicular step (right rows down, down
    # columns left).
    edges = trees & (trees >> (down * stride + right))
    return (edges & (edges >> (right * stride - down))).bit_count()


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at all four corners."""
    forest = _parse(text)
    return sum(
        _count_squares(forest, side, 0) for side in range(1, forest.max_span + 1)
    )


def part_two(text: str) -> int:
    """Count squares at any rotation with a tree at all four corners.

    Every square has exactly one edge with right > 0 and down >= 0 that has
    the square on its lower-left side, and its bounding box has side
    right + down. Enumerating those edges counts each square once.
    """
    forest = _parse(text)
    return sum(
        _count_squares(forest, right, down)
        for right in range(1, forest.max_span + 1)
        for down in range(forest.max_span - right + 1)
    )


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
