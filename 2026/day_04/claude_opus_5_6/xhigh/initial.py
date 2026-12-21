"""Solve Advent of Code 2026 Day 4: Perilous Pier."""

from pathlib import Path

UNKNOWN = "?"


def matches_period(barcode: str, period: int) -> bool:
    """Check whether repeating some `period` instructions gives the barcode.

    Positions that share an index modulo `period` are printed by the same
    instruction, so their known colours must all agree.
    """
    return all(
        len(set(barcode[start::period]) - {UNKNOWN}) <= 1 for start in range(period)
    )


def min_instructions(barcode: str) -> int:
    """Return the fewest instructions that can print the barcode."""
    return next(
        period
        for period in range(1, len(barcode) + 1)
        if matches_period(barcode, period)
    )


def part_one(text: str) -> int | str:
    """Return the total number of instructions needed for all barcodes."""
    return sum(min_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int | str:
    """Return the instructions needed when all lines form one barcode."""
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    # The input sits in the day folder, two levels above this effort folder.
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
