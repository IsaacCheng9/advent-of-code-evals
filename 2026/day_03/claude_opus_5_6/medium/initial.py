"""Solve Advent of Code 2026 Day 3."""

from itertools import combinations
from pathlib import Path


def part_one(text: str) -> int | str:
    """Count grid-aligned squares with a tree at all four corners."""
    rows = [[x for x, cell in enumerate(line) if cell == "#"] for line in text.split()]
    trees = {(x, y) for y, row in enumerate(rows) for x in row}

    # Treat each pair of trees in a row as the top edge of a square, then
    # check for the two bottom corners.
    return sum(
        (left, y + right - left) in trees and (right, y + right - left) in trees
        for y, row in enumerate(rows)
        for left, right in combinations(row, 2)
    )


def part_two(text: str) -> int | str | None:
    """Count squares at any rotation with a tree at all four corners."""
    points = [
        (x, y)
        for y, line in enumerate(text.split())
        for x, cell in enumerate(line)
        if cell == "#"
    ]
    trees = set(points)

    # Walking a square's corners in a fixed direction turns each edge by 90
    # degrees, so exactly one edge has dx > 0 and dy >= 0. Count each square
    # from that edge only, rotating it to locate the other two corners.
    return sum(
        (x1 - dy, y1 + dx) in trees and (x2 - dy, y2 + dx) in trees
        for (x1, y1), (x2, y2) in combinations(points, 2)
        if (dx := x2 - x1) > 0 and (dy := y2 - y1) >= 0
    )


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
