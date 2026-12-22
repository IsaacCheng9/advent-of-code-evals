"""Solve Advent of Code 2026 Day 3: Foggy Forest."""

from itertools import combinations
from pathlib import Path

type Point = tuple[int, int]


def parse_trees(text: str) -> list[Point]:
    """Return the (x, y) position of each tree, ordered by row then column."""
    return [
        (x, y)
        for y, line in enumerate(text.split())
        for x, cell in enumerate(line)
        if cell == "#"
    ]


def count_squares(trees: list[Point], *, allow_rotated: bool) -> int:
    """Count the squares that have a tree at all four corners.

    Args:
        trees: Tree positions, ordered by row then column.
        allow_rotated: Whether to include squares that are not grid-aligned.

    Returns:
        The number of distinct squares.
    """
    tree_set = set(trees)
    count = 0

    for (x1, y1), (x2, y2) in combinations(trees, 2):
        dx, dy = x2 - x1, y2 - y1

        # Going around a square turns its edge by 90 degrees at each corner,
        # so exactly one edge has dx > 0 and dy >= 0. Use only that edge to
        # count each square once. The tree order already guarantees dy >= 0.
        if dx <= 0 or (dy != 0 and not allow_rotated):
            continue

        # Rotate the edge (dx, dy) to (-dy, dx) to reach the other corners.
        if (x1 - dy, y1 + dx) in tree_set and (x2 - dy, y2 + dx) in tree_set:
            count += 1

    return count


def part_one(text: str) -> int:
    """Count the grid-aligned squares."""
    return count_squares(parse_trees(text), allow_rotated=False)


def part_two(text: str) -> int:
    """Count the squares at any rotation."""
    return count_squares(parse_trees(text), allow_rotated=True)


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
