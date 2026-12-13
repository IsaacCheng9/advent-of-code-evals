"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys

UNKNOWN = "?"


def fits_period(barcode: str, period: int) -> bool:
    """Return whether repeating some `period`-length pattern yields `barcode`.

    Every residue class `barcode[offset::period]` is printed by the same
    instruction, so it may contain at most one known colour.
    """
    return all(
        len(set(barcode[offset::period]) - {UNKNOWN}) <= 1 for offset in range(period)
    )


def min_instructions(barcode: str) -> int:
    """Return the fewest printer instructions that reproduce `barcode`."""
    return next(
        period for period in range(1, len(barcode) + 1) if fits_period(barcode, period)
    )


def part_one(text: str) -> int:
    return sum(min_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int:
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as file:
        data = file.read()
    print(part_one(data))
    print(part_two(data))
