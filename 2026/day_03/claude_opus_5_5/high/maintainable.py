"""Advent of Code 2026 Day 3: Foggy Forest."""

import sys
from itertools import combinations
from pathlib import Path

type Position = tuple[int, int]

TREE = "#"


def parse_trees(text: str) -> set[Position]:
    """Return the (row, column) position of every tree in the map."""
    return {
        (row, col)
        for row, line in enumerate(text.splitlines())
        for col, cell in enumerate(line)
        if cell == TREE
    }


def count_squares(trees: set[Position], *, axis_aligned: bool) -> int:
    """Count squares whose four corners are all trees.

    Every square has four edge vectors: v, its 90-degree rotation, and their
    negations. Exactly one of these points into the half-open quadrant
    dr >= 0, dc > 0, and it runs along two opposite (parallel) edges. Taking
    each tree pair a -> b with such a vector as a candidate edge, and looking
    for the remaining corners on one fixed side, offset by (dc, -dr), means
    only one of those two edges finds the square, so each is counted once.

    Pairs from a sorted list always have dr >= 0, so only dc needs checking.

    Args:
        trees: Positions of all trees.
        axis_aligned: Whether to count only grid-aligned squares, whose
            canonical edge is horizontal (dr == 0).

    Returns:
        The number of distinct squares.
    """
    count = 0
    for (r1, c1), (r2, c2) in combinations(sorted(trees), 2):
        dr, dc = r2 - r1, c2 - c1
        if dc <= 0 or (axis_aligned and dr != 0):
            continue
        if (r1 + dc, c1 - dr) in trees and (r2 + dc, c2 - dr) in trees:
            count += 1
    return count


def part_one(text: str) -> int:
    """Count grid-aligned squares with trees at all four corners."""
    return count_squares(parse_trees(text), axis_aligned=True)


def part_two(text: str) -> int:
    """Count squares at any rotation with trees at all four corners."""
    return count_squares(parse_trees(text), axis_aligned=False)


if __name__ == "__main__":
    default_input = Path(__file__).parents[2] / "input.txt"
    data = Path(sys.argv[1] if len(sys.argv) > 1 else default_input).read_text()
    print(part_one(data))
    print(part_two(data))
