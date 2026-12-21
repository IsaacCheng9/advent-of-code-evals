"""Solve Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path


def min_instructions(barcode: str) -> int:
    """Return the shortest repeating instruction length for a barcode.

    A length works when all positions sharing the same remainder modulo that
    length contain at most one distinct known color.
    """
    return next(
        length
        for length in range(1, len(barcode) + 1)
        if all(len(set(barcode[start::length]) - {"?"}) <= 1 for start in range(length))
    )


def part_one(text: str) -> int | str:
    """Return the total instructions needed to reprint every barcode."""
    return sum(min_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int | str | None:
    """Return the instructions needed to print all lines as one barcode."""
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    default_path = Path(__file__).resolve().parents[2] / "input.txt"
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    puzzle_input = input_path.read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
