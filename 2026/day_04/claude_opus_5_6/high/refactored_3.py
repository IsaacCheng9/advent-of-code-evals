"""Solve Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from itertools import count
from pathlib import Path

UNKNOWN = "?"


def can_repeat(barcode: str, length: int) -> bool:
    """Return whether some instruction list of this length prints the barcode.

    Instruction `i` prints every `length`-th position starting at `i`, so those
    positions must share at most one known color.
    """
    for start in range(length):
        # Always include the unknown marker so that a valid slice has at most
        # two distinct symbols, whether or not it contains unreadable colors.
        if len({UNKNOWN, *barcode[start::length]}) > 2:
            return False
    return True


def min_instructions(barcode: str) -> int:
    """Return the length of the shortest instruction list for a barcode."""
    # The search always ends, as a barcode can be its own instruction list.
    return next(length for length in count(1) if can_repeat(barcode, length))


def part_one(text: str) -> int:
    """Return the total instructions needed to reprint every barcode."""
    return sum(map(min_instructions, text.split()))


def part_two(text: str) -> int:
    """Return the instructions needed to print all lines as one barcode."""
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    default_path = Path(__file__).resolve().parents[2] / "input.txt"
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    puzzle_input = input_path.read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
