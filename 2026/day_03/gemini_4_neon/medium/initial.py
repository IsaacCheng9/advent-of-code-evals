"""Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path


def part_one(text: str) -> int | str:
    """Count grid-aligned squares with trees at all four corners.

    Args:
        text: Puzzle input containing a grid of '#' (trees) and '.' (ground).

    Returns:
        Total number of grid-aligned squares formed by four trees.
    """
    grid = [line.strip() for line in text.splitlines() if line.strip()]
    num_rows = len(grid)
    count = 0

    for r, row in enumerate(grid):
        tree_cols = [c for c, ch in enumerate(row) if ch == "#"]
        num_trees = len(tree_cols)
        for i in range(num_trees):
            c1 = tree_cols[i]
            for j in range(i + 1, num_trees):
                c2 = tree_cols[j]
                r2 = r + (c2 - c1)
                if r2 >= num_rows:
                    break
                bottom_row = grid[r2]
                if (
                    c2 < len(bottom_row)
                    and bottom_row[c1] == "#"
                    and bottom_row[c2] == "#"
                ):
                    count += 1

    return count


def part_two(text: str) -> int | str:
    """Count squares at any rotation with trees at all four corners.

    Each square has a unique lexicographically smallest vertex A = (r1, c1).
    Its two incident edges from A are uniquely determined by a vector
    (dr, dc) with dr >= 0 and dc > 0, and its 90-degree rotation (dc, -dr).

    Args:
        text: Puzzle input containing a grid of '#' (trees) and '.' (ground).

    Returns:
        Total number of squares (at any rotation) formed by four trees.
    """
    grid = [line.strip() for line in text.splitlines() if line.strip()]
    num_rows = len(grid)
    trees = [
        (r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch == "#"
    ]
    tree_set = set(trees)
    num_trees = len(trees)
    count = 0

    for i in range(num_trees):
        r1, c1 = trees[i]
        for j in range(i + 1, num_trees):
            r2, c2 = trees[j]
            dc = c2 - c1
            if dc <= 0:
                continue
            dr = r2 - r1
            r4 = r2 + dc
            c3 = c1 - dr
            if r4 >= num_rows or c3 < 0:
                continue
            if (r1 + dc, c3) in tree_set and (r4, c2 - dr) in tree_set:
                count += 1

    return count


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
