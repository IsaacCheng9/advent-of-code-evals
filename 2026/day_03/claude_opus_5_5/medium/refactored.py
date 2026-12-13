"""Advent of Code 2026 Day 3: Foggy Forest."""

import sys
from itertools import combinations
from pathlib import Path

# Row stride for packing (row, col) into one int as row * STRIDE + col. It
# must be even and exceed twice any column (including the off-grid columns of
# candidate corners) so that distinct cells never share a key.
STRIDE = 1 << 16


def parse_trees(text: str) -> list[tuple[int, int]]:
    """Return the (row, col) of every tree in reading order."""
    return [
        (r, c)
        for r, line in enumerate(text.splitlines())
        for c, ch in enumerate(line)
        if ch == "#"
    ]


def part_one(text: str) -> int:
    """Count grid-aligned squares whose four corners are all trees.

    Treat each pair of trees in a row as a square's top edge of side d, and
    check the two cells d rows below.
    """
    trees = parse_trees(text)
    occupied = {r * STRIDE + c for r, c in trees}
    rows: dict[int, list[int]] = {}
    for r, c in trees:
        rows.setdefault(r, []).append(c)
    return sum(
        (r + c2 - c1) * STRIDE + c1 in occupied
        and (r + c2 - c1) * STRIDE + c2 in occupied
        for r, cols in rows.items()
        for c1, c2 in combinations(cols, 2)
    )


def part_two(text: str) -> int:
    """Count squares at any rotation whose four corners are all trees.

    Treat each pair of trees p, q as a square's diagonal. The other corners
    are (p + q +/- rot90(q - p)) / 2, which are lattice points only when
    row + col has the same parity at p and q, so pair trees within each
    parity class only. Packing cells as row * STRIDE + col (STRIDE even)
    lets each corner be computed and looked up as a single int. Each square
    has two diagonals, so halve the total.
    """
    trees = parse_trees(text)
    occupied = {r * STRIDE + c for r, c in trees}
    classes: tuple[list[tuple[int, int]], ...] = ([], [])
    for r, c in trees:
        classes[(r + c) % 2].append((r, c))

    total = 0
    for group in classes:
        for (r1, c1), (r2, c2) in combinations(group, 2):
            centre2 = (r1 + r2) * STRIDE + (c1 + c2)
            rotated = (c1 - c2) * STRIDE + (r2 - r1)
            if (centre2 + rotated) // 2 in occupied and (
                centre2 - rotated
            ) // 2 in occupied:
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
