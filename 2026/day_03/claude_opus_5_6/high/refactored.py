"""Solve Advent of Code 2026 Day 3: Foggy Forest."""

from pathlib import Path


def pack_grid(text: str) -> tuple[int, int, int]:
    """Pack the map into a single integer with one set bit per tree.

    Pad each row to almost twice its width, so that moving sideways off the map
    lands on empty padding rather than on a tree in a neighbouring row.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The packed trees, the bit distance between vertically adjacent cells,
        and the longest square side that fits in the map.
    """
    lines = text.split()
    width = len(lines[0])
    stride = 2 * width - 1
    bits = "".join(line.ljust(stride, ".") for line in lines)
    trees = int(bits.replace(".", "0").replace("#", "1"), 2)
    return trees, stride, min(len(lines), width) - 1


def count_squares(trees: int, stride: int, across: int, down: int) -> int:
    """Count squares with one side spanning the given distances.

    Args:
        trees: Packed trees from `pack_grid`.
        stride: Bit distance between vertically adjacent cells.
        across: Columns spanned by the side.
        down: Rows spanned by the side.

    Returns:
        The number of squares with trees at all four corners.
    """
    # Turning the side (down, across) by 90 degrees gives (across, -down).
    side = down * stride + across
    turned_side = across * stride - down
    # Find trees at both ends of the side, then find two such matching sides
    # that are separated by the turned side.
    pairs = trees & (trees >> side)
    return (pairs & (pairs >> turned_side)).bit_count()


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at all four corners.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The number of grid-aligned squares of any size in the map.
    """
    trees, stride, max_side = pack_grid(text)
    return sum(count_squares(trees, stride, side, 0) for side in range(1, max_side + 1))


def part_two(text: str) -> int:
    """Count squares at any rotation with a tree at all four corners.

    Args:
        text: Map of the forest, with `#` for trees and `.` for ground.

    Returns:
        The number of squares of any size and rotation in the map.
    """
    trees, stride, max_side = pack_grid(text)
    # Exactly one side direction of each square has across > 0 and down >= 0,
    # and the square's bounding box is across + down cells wide and tall.
    return sum(
        count_squares(trees, stride, across, down)
        for across in range(1, max_side + 1)
        for down in range(max_side - across + 1)
    )


if __name__ == "__main__":
    puzzle_input = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
