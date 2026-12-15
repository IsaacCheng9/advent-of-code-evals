from pathlib import Path


def part_one(text: str) -> int | str:
    """Count grid-aligned squares with trees at all four corners."""
    bits = str.maketrans(".#", "01")
    rows = [int(line.translate(bits), 2) for line in text.splitlines()]
    total = 0
    for bottom, row in enumerate(rows):
        for top in range(bottom):
            # Match columns with trees in both rows, then pair columns
            # separated by the vertical distance between the rows.
            common = row & rows[top]
            total += (common & (common >> (bottom - top))).bit_count()
    return total


def part_two(text: str) -> int | str:
    """Count squares at any rotation with trees at all four corners."""
    trees = {
        (x, y)
        for y, row in enumerate(text.splitlines())
        for x, cell in enumerate(row)
        if cell == "#"
    }
    total = 0
    for x, y in trees:
        for right, down in trees:
            # Choose the unique edge pointing right and level or downhill.
            if right <= x or down < y:
                continue
            # Rotate the edge clockwise by 90 degrees to find the other side.
            dx, dy = right - x, down - y
            if (x - dy, y + dx) in trees and (right - dy, down + dx) in trees:
                total += 1
    return total


if __name__ == "__main__":
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
