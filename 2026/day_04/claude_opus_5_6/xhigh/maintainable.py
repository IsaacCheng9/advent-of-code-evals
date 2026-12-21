"""Solve Advent of Code 2026 Day 4: Perilous Pier.

The printer repeats its instructions until the barcode is complete, so the
fewest instructions needed is the barcode's smallest repeating period, where
an illegible colour matches anything.
"""

from pathlib import Path

ILLEGIBLE = "?"


def can_print(barcode: str, num_instructions: int) -> bool:
    """Check whether some sequence of this many instructions fits the barcode.

    Each instruction prints every `num_instructions`-th colour from its own
    position onwards, so the legible colours among those must all agree.
    """
    for position in range(num_instructions):
        printed_colours = set(barcode[position::num_instructions])
        if len(printed_colours - {ILLEGIBLE}) > 1:
            return False
    return True


def fewest_instructions(barcode: str) -> int:
    """Return the fewest instructions that can print a non-empty barcode."""
    # One instruction per colour always works, so the search always succeeds.
    candidates = range(1, len(barcode) + 1)
    return next(count for count in candidates if can_print(barcode, count))


def part_one(text: str) -> int:
    """Return the total instructions needed to print each line's barcode."""
    return sum(fewest_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int:
    """Return the instructions needed to print all lines as one barcode."""
    return fewest_instructions("".join(text.split()))


if __name__ == "__main__":
    # The input sits in the day folder, two levels above this effort folder.
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
