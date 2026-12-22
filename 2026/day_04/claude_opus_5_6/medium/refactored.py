"""Solve Advent of Code 2026 Day 4."""

from pathlib import Path

UNKNOWN = "?"


def can_repeat(barcode: str, period: int) -> bool:
    """Return whether repeating some `period` instructions prints a barcode."""
    for start in range(period):
        # One instruction prints every position in this slice, so the slice may
        # hold at most one known colour besides the unknown marker.
        if len({UNKNOWN, *barcode[start::period]}) > 2:
            return False
    return True


def min_instructions(barcode: str) -> int:
    """Return the length of the shortest sequence that prints a barcode."""
    period = 1
    # A period as long as the barcode always works, so the search terminates.
    while not can_repeat(barcode, period):
        period += 1
    return period


def part_one(text: str) -> int:
    """Return the total instructions needed to print each line's barcode."""
    return sum(map(min_instructions, text.split()))


def part_two(text: str) -> int:
    """Return the instructions needed for all lines joined as one barcode."""
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    puzzle = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle))
    print(part_two(puzzle))
