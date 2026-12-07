"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path


def min_period(barcode: str) -> int:
    """Return the shortest instruction count that reproduces a barcode.

    A period p works when, for every residue class r mod p, all legible
    colours at positions congruent to r agree. Unknown positions ('?') are
    free, so a class is consistent when it holds at most one distinct known
    colour. The barcode length itself always works, so the search terminates.

    Args:
        barcode: Barcode of colour letters, with '?' for illegible positions.

    Returns:
        The minimum number of printer instructions.
    """
    n = len(barcode)
    for period in range(1, n + 1):
        if all(len(set(barcode[r::period]) - {"?"}) <= 1 for r in range(period)):
            return period
    return max(n, 1)


def part_one(text: str) -> int | str:
    """Sum the minimum instruction counts over all barcodes."""
    return sum(min_period(line) for line in text.split())


def part_two(text: str) -> int | str:
    """Return the instruction count for all lines joined into one barcode."""
    return min_period("".join(text.split()))


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    data = path.read_text()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
