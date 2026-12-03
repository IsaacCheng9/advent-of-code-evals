"""Advent of Code 2026 Day 3: Foggy Forest."""

import sys
from pathlib import Path


def part_one(text: str) -> int:
    """Count grid-aligned squares whose four corners are all trees.

    For each pair of trees on the same row, the column gap fixes the side
    length, so only the two corners directly below need checking.
    """
    rows = [line for line in text.splitlines() if line.strip()]
    trees = {
        (r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == "#"
    }
    by_row: dict[int, list[int]] = {}
    for r, c in sorted(trees):
        by_row.setdefault(r, []).append(c)

    count = 0
    for r, cols in by_row.items():
        for i, c1 in enumerate(cols):
            for c2 in cols[i + 1 :]:
                d = c2 - c1
                if (r + d, c1) in trees and (r + d, c2) in trees:
                    count += 1
    return count


def part_two(text: str) -> int:
    """Count squares at any rotation whose four corners are all trees.

    Each square has exactly two parallel edges whose vector (dr, dc) satisfies
    dr >= 0 and dc > 0, and they lie on opposite sides of the square. Taking
    each such edge a -> b and checking only the corners obtained by rotating
    the edge vector one fixed way, (dc, -dr), counts every square once.
    """
    rows = [line for line in text.splitlines() if line.strip()]
    trees = sorted(
        (r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == "#"
    )
    tree_set = set(trees)

    count = 0
    for i, (r1, c1) in enumerate(trees):
        for r2, c2 in trees[i + 1 :]:
            dr, dc = r2 - r1, c2 - c1
            if dc <= 0:
                continue
            if (r1 + dc, c1 - dr) in tree_set and (r2 + dc, c2 - dr) in tree_set:
                count += 1
    return count


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).parents[2] / "input.txt"
    )
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
