"""Advent of Code 2026 Day 3: Foggy Forest."""

import sys
from bisect import bisect_right
from pathlib import Path


def _count_squares(text: str, *, rotated: bool) -> int:
    """Count squares whose four corners are all trees.

    Every square has exactly one pair of opposite edges whose vector (dr, dc)
    satisfies dr >= 0 and dc > 0. Each such edge a -> b is extended by
    rotating it a quarter turn to (dc, -dr), which gives the remaining corners
    a + (dc, -dr) and b + (dc, -dr), so every square is counted exactly once.
    Grid-aligned squares are the special case dr == 0.

    The edge's start a is fixed first, then the end b is searched only within
    the bounds that keep the other two corners on the map: dr <= c1 so the
    left corner's column stays non-negative, and r2 + dc < height so the bottom
    corners' row stays in range. This also makes the string indexing safe.

    Args:
        text: The puzzle input map of '#' trees and '.' ground.
        rotated: Whether to include squares at any rotation.

    Returns:
        The number of squares found.
    """
    grid = text.split()
    height = len(grid)
    cols_by_row = [[c for c, ch in enumerate(row) if ch == "#"] for row in grid]

    count = 0
    for r1, cols1 in enumerate(cols_by_row):
        for c1 in cols1:
            max_dr = min(c1, height - 1 - r1) if rotated else 0
            for dr in range(max_dr + 1):
                r2 = r1 + dr
                cols2 = cols_by_row[r2]
                max_c2 = c1 + (height - 1 - r2)
                lo = bisect_right(cols2, c1)
                hi = bisect_right(cols2, max_c2, lo)
                for c2 in cols2[lo:hi]:
                    dc = c2 - c1
                    if grid[r1 + dc][c1 - dr] == "#" and grid[r2 + dc][c2 - dr] == "#":
                        count += 1
    return count


def part_one(text: str) -> int:
    """Count grid-aligned squares whose four corners are all trees."""
    return _count_squares(text, rotated=False)


def part_two(text: str) -> int:
    """Count squares at any rotation whose four corners are all trees."""
    return _count_squares(text, rotated=True)


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).parents[2] / "input.txt"
    )
    data = path.read_text()
    print(part_one(data))
    print(part_two(data))
