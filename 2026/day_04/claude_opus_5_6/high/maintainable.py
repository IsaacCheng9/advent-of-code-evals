"""Solve Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path

UNREADABLE = "?"


def can_print(barcode: str, instruction_count: int) -> bool:
    """Return whether this many repeating instructions can print a barcode.

    Each instruction prints every `instruction_count`-th position, so those
    positions must not contain two different readable colors.
    """
    for start in range(instruction_count):
        colors = set(barcode[start::instruction_count]) - {UNREADABLE}
        if len(colors) > 1:
            return False
    return True


def min_instructions(barcode: str) -> int:
    """Return the fewest repeating instructions that print a barcode."""
    # One instruction per position always works, so a non-empty barcode always
    # has a match.
    return next(
        count for count in range(1, len(barcode) + 1) if can_print(barcode, count)
    )


def part_one(text: str) -> int:
    """Return the total instructions needed to print each line's barcode."""
    return sum(min_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int:
    """Return the instructions needed to print all lines as one barcode."""
    return min_instructions("".join(text.split()))


def main() -> None:
    """Print both answers for the given input path or the default input."""
    default_path = Path(__file__).resolve().parents[2] / "input.txt"
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    text = input_path.read_text()
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
