"""Advent of Code 2026 Day 3: Foggy Forest."""

import sys
from pathlib import Path


def part_one(text: str) -> int | str:
    """Count grid-aligned squares whose four corners are all trees."""
    grid = text.splitlines()
    trees = {
        (r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch == "#"
    }
    total = 0
    for r, row in enumerate(grid):
        cols = [c for c, ch in enumerate(row) if ch == "#"]
        for i, c1 in enumerate(cols):
            for c2 in cols[i + 1 :]:
                d = c2 - c1
                if (r + d, c1) in trees and (r + d, c2) in trees:
                    total += 1
    return total


def part_two(text: str) -> int | str | None:
    """Count squares at any rotation whose four corners are all trees.

    Treat each unordered pair of trees as a diagonal. With p and q as the
    diagonal ends, the other corners are ((p + q) +/- rot90(q - p)) / 2,
    which are lattice points only when the coordinate sum of p and q is even.
    Each square has two diagonals, so halve the total.
    """
    trees = [
        (r, c)
        for r, row in enumerate(text.splitlines())
        for c, ch in enumerate(row)
        if ch == "#"
    ]
    tree_set = set(trees)
    total = 0
    for i, (r1, c1) in enumerate(trees):
        for r2, c2 in trees[i + 1 :]:
            if (r1 + c1 + r2 + c2) % 2:
                continue
            sr, sc = r1 + r2, c1 + c2
            dr, dc = r2 - r1, c2 - c1
            if ((sr - dc) // 2, (sc + dr) // 2) in tree_set and (
                (sr + dc) // 2,
                (sc - dr) // 2,
            ) in tree_set:
                total += 1
    return total // 2


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).parents[2] / "input.txt"
    )
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
