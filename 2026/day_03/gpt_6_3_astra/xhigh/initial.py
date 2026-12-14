import sys


def part_one(text: str) -> int | str:
    """Count grid-aligned squares with a tree at each corner.

    Args:
        text: Forest map with one row per line.

    Returns:
        The number of squares of all side lengths.
    """
    rows = [
        int(line.replace(".", "0").replace("#", "1"), 2) for line in text.splitlines()
    ]
    total = 0
    for bottom, row in enumerate(rows):
        for top in range(bottom):
            # Match columns with trees in both rows, then pair columns
            # separated by the same distance as the rows.
            common = row & rows[top]
            total += (common & (common >> (bottom - top))).bit_count()
    return total


def part_two(text: str) -> int | str:
    """Count squares at any rotation with a tree at each corner.

    Args:
        text: Forest map with one row per line.

    Returns:
        The number of distinct squares, including grid-aligned ones.
    """
    trees = {
        (x, y)
        for y, row in enumerate(text.splitlines())
        for x, cell in enumerate(row)
        if cell == "#"
    }
    total = 0
    for x, y in trees:
        for u, v in trees:
            # Choose the unique clockwise edge pointing right and either
            # down or horizontally across the top of the square.
            if u <= x or v < y:
                continue
            dx, dy = u - x, v - y
            # Rotate the edge 90 degrees clockwise and shift both endpoints.
            if (x - dy, y + dx) in trees and (u - dy, v + dx) in trees:
                total += 1
    return total


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
