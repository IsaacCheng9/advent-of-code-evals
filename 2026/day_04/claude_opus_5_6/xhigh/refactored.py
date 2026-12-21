"""Solve Advent of Code 2026 Day 4: Perilous Pier."""

from pathlib import Path

UNKNOWN = "?"


def can_print(barcode: str, instruction_count: int) -> bool:
    """Check whether some list of `instruction_count` colours fits the barcode.

    Each instruction prints every `instruction_count`-th position, so those
    positions may show at most one known colour between them.
    """
    # Always include UNKNOWN so that a valid set holds it plus one colour.
    return all(
        len({UNKNOWN, *barcode[start::instruction_count]}) <= 2
        for start in range(instruction_count)
    )


def min_instructions(barcode: str) -> int:
    """Return the fewest instructions that can print the barcode."""
    return next(
        count for count in range(1, len(barcode) + 1) if can_print(barcode, count)
    )


def part_one(text: str) -> int:
    """Return the total number of instructions needed for all barcodes."""
    return sum(min_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int:
    """Return the instructions needed when all lines form one barcode."""
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
