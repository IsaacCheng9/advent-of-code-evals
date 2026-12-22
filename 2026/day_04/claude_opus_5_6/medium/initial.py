"""Solve Advent of Code 2026 Day 4."""

from pathlib import Path


def min_instructions(barcode: str) -> int:
    """Return the shortest repeating period consistent with a barcode."""
    for period in range(1, len(barcode)):
        # Positions sharing a remainder print the same colour, so each such
        # group may contain at most one distinct known colour.
        if all(
            len(set(barcode[start::period]) - {"?"}) <= 1 for start in range(period)
        ):
            return period
    return len(barcode)


def part_one(text: str) -> int | str:
    """Return the total number of instructions needed for all barcodes."""
    return sum(map(min_instructions, text.split()))


def part_two(text: str) -> int | str:
    """Return the instructions needed for the lines joined as one barcode."""
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
