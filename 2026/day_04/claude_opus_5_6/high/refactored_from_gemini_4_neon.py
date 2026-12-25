"""Advent of Code 2026 Day 4: Perilous Pier."""

from functools import cache
from pathlib import Path

UNKNOWN = "?"
COLORS = "roygbv"

# Map each color to a table that rewrites a barcode as binary digits, with a 1
# wherever that color appears.
BINARY_TABLES = {
    color: str.maketrans(
        {symbol: str(int(symbol == color)) for symbol in COLORS + UNKNOWN}
    )
    for color in COLORS
}


@cache
def min_instructions(barcode: str) -> int:
    """Return the fewest repeating instructions that print a barcode.

    Represent each color's positions as an integer bitmask, so that one shift
    and AND compares every pair of positions a given distance apart.

    Args:
        barcode: Damaged barcode of color letters and unknown markers.

    Returns:
        Smallest positive period consistent with every known color.
    """
    colors = set(barcode) - {UNKNOWN}
    if len(colors) <= 1:
        return 1

    masks = [int(barcode.translate(BINARY_TABLES[c]), 2) for c in colors]
    known = sum(masks)
    # Pair each color's positions with those of all other known colors.
    color_pairs = [(mask, known ^ mask) for mask in masks]
    length = len(barcode)

    def is_valid(period: int) -> bool:
        """Check that no multiple of the period separates two colors."""
        return not any(
            mask & (others >> distance)
            for distance in range(period, length, period)
            for mask, others in color_pairs
        )

    # A single repeated color is already ruled out, and a period equal to the
    # length is always valid.
    return next(filter(is_valid, range(2, length + 1)))


def part_one(text: str) -> int:
    """Return the total instructions needed to print each line's barcode."""
    return sum(map(min_instructions, text.split()))


def part_two(text: str) -> int:
    """Return the instructions needed to print all lines as one barcode."""
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
