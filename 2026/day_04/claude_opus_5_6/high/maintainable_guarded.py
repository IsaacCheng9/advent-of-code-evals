"""Solve Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path

UNKNOWN_COLOR = frozenset("?")


def can_print(barcode: str, length: int) -> bool:
    """Check whether some instruction list of this length prints the barcode.

    Each instruction prints every `length`-th position, so those positions
    must not contain two different known colors.
    """
    for start in range(length):
        colors = set(barcode[start::length]) - UNKNOWN_COLOR
        if len(colors) > 1:
            return False
    return True


def min_instructions(barcode: str) -> int:
    """Return the length of the shortest instruction list for a barcode."""
    length = 1
    while not can_print(barcode, length):
        length += 1
    return length


def part_one(text: str) -> int:
    """Return the total instructions needed to print each line's barcode."""
    return sum(min_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int:
    """Return the instructions needed to print all lines as one barcode."""
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    default_path = Path(__file__).resolve().parents[2] / "input.txt"
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    puzzle_input = input_path.read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
