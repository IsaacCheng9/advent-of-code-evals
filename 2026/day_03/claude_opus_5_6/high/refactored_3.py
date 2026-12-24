"""Solve Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path


def parse_forest(text: str) -> tuple[int, int, int]:
    """Pack the map into one integer with a bit set for each tree.

    Pad each row with ground to twice its width, so that moving sideways by
    less than the map's width never lands on a tree in a neighbouring row.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The tree bitmask, the padded row width, and the exclusive upper bound
        on the side of a grid-aligned square that fits in the map.
    """
    lines = text.split()
    width = len(lines[0])
    stride = 2 * width
    cells = "".join(line.ljust(stride, ".") for line in lines)
    trees = int(cells.replace(".", "0").replace("#", "1"), 2)
    return trees, stride, min(len(lines), width)


def count_squares(trees: int, stride: int, down: int, right: int) -> int:
    """Count squares with one side spanning the given offset.

    Args:
        trees: Tree bitmask with rows of `stride` bits.
        stride: Number of bits per row.
        down: Rows spanned by the side.
        right: Columns spanned by the side.

    Returns:
        The number of squares with trees at all four corners.
    """
    # Mark each pair of trees that forms the side, then match each marked side
    # with its opposite side. A quarter turn maps the side (down, right) to
    # (right, -down), which is the offset between the two.
    sides = trees & (trees >> (down * stride + right))
    return (sides & (sides >> (right * stride - down))).bit_count()


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at all four corners.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The number of squares of any size in the map.
    """
    trees, stride, limit = parse_forest(text)
    return sum(count_squares(trees, stride, 0, side) for side in range(1, limit))


def part_two(text: str) -> int:
    """Count squares at any rotation with a tree at all four corners.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The number of squares of any size and rotation in the map.
    """
    trees, stride, limit = parse_forest(text)
    # Exactly one side of each square points right and not up when walking
    # around it, so these offsets cover each square once. The square's bounding
    # box has side down + right, which must fit in the map.
    return sum(
        count_squares(trees, stride, down, right)
        for down in range(limit)
        for right in range(1, limit - down)
    )


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
