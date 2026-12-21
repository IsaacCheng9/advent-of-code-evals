"""Solve Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path

UNKNOWN = "?"


def can_print(barcode: str, length: int) -> bool:
    """Check whether some instruction list of this length prints a barcode.

    Each instruction prints every `length`-th color from its own offset, so
    those positions must share at most one known color. Wrong lengths usually
    conflict within the first few offsets, which keeps rejection cheap.
    """
    return all(
        len({UNKNOWN, *barcode[offset::length]}) <= 2 for offset in range(length)
    )


def min_instructions(barcode: str) -> int:
    """Return the fewest instructions that print a barcode when repeated."""
    return next(
        length for length in range(1, len(barcode) + 1) if can_print(barcode, length)
    )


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
