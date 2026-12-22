"""Solve Advent of Code 2026 Day 3."""

from pathlib import Path


class Forest:
    """Hold a tree map as one big integer with a bit set for every tree.

    Shifting the integer moves the whole map, so a few bitwise operations test
    every possible position of a square at once.
    """

    def __init__(self, text: str) -> None:
        """Parse a map of trees (`#`) and ground (`.`)."""
        lines = text.split()
        width = len(lines[0])
        # The largest square with both dimensions inside the map.
        self.max_size = min(width, len(lines)) - 1
        # Pad each row with a map's width of ground so that corners falling off
        # either side land on padding instead of wrapping onto another row.
        self.stride = 2 * width
        padded = "".join(line.ljust(self.stride, ".") for line in lines)
        self.trees = int(padded.replace(".", "0").replace("#", "1"), 2)

    def count_squares(self, dx: int, dy: int) -> int:
        """Count the squares that have (dx, dy) as one of their edges."""
        edge = dy * self.stride + dx
        # Turning the edge (dx, dy) by 90 degrees gives (-dy, dx).
        turned_edge = dx * self.stride - dy

        # Mark the trees with another tree one edge away, then the marks with
        # another mark one turned edge away. Those are complete squares.
        pairs = self.trees & (self.trees >> edge)
        return (pairs & (pairs >> turned_edge)).bit_count()


def part_one(text: str) -> int:
    """Count grid-aligned squares with a tree at all four corners."""
    forest = Forest(text)
    return sum(forest.count_squares(size, 0) for size in range(1, forest.max_size + 1))


def part_two(text: str) -> int:
    """Count squares at any rotation with a tree at all four corners."""
    forest = Forest(text)
    # Exactly one edge of a square has dx > 0 and dy >= 0 when walking around
    # it in a fixed direction, so these edges cover each square once. A square
    # spans dx + dy cells in both dimensions, which limits it to the map size.
    return sum(
        forest.count_squares(size - dy, dy)
        for size in range(1, forest.max_size + 1)
        for dy in range(size)
    )


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle)}")
    print(f"Part 2: {part_two(puzzle)}")
