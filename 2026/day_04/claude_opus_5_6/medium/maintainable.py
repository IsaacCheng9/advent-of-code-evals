"""Solve Advent of Code 2026 Day 4: Perilous Pier."""

from pathlib import Path

UNKNOWN_COLOUR = "?"
INPUT_PATH = Path(__file__).parents[2] / "input.txt"


def can_repeat_every(barcode: str, period: int) -> bool:
    """Return whether a repeating sequence of this length fits the barcode.

    Positions that are a multiple of `period` apart are printed by the same
    instruction, so their known colours must all match.
    """
    return all(
        len(set(barcode[offset::period]) - {UNKNOWN_COLOUR}) <= 1
        for offset in range(period)
    )


def min_instructions(barcode: str) -> int:
    """Return the fewest instructions that can print a non-empty barcode."""
    # A period equal to the barcode length always fits, so a match exists.
    return next(
        period
        for period in range(1, len(barcode) + 1)
        if can_repeat_every(barcode, period)
    )


def part_one(text: str) -> int:
    """Return the total instructions needed to print each line's barcode."""
    return sum(min_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int:
    """Return the instructions needed to print all lines as one barcode."""
    return min_instructions("".join(text.split()))


def main() -> None:
    """Print the answers for the puzzle input."""
    text = INPUT_PATH.read_text()
    print(part_one(text))
    print(part_two(text))


if __name__ == "__main__":
    main()
