"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path

UNKNOWN = "?"


def fits_period(barcode: str, period: int) -> bool:
    """Return whether repeating `period` instructions can print the barcode.

    Instruction r prints every position congruent to r modulo the period, so
    each of those positions must agree on a single known colour.
    """
    return all(
        len(set(barcode[offset::period]) - {UNKNOWN}) <= 1 for offset in range(period)
    )


def min_instructions(barcode: str) -> int:
    """Return the fewest instructions that reproduce the barcode.

    Try each period in increasing order. A period equal to the barcode length
    always fits, so the search terminates. Each check is O(n) worst case, but
    `all` stops at the first conflicting offset, so most periods are rejected
    almost immediately in practice.
    """
    return next(
        period for period in range(1, len(barcode) + 1) if fits_period(barcode, period)
    )


def part_one(text: str) -> int:
    """Sum the minimum instruction counts over every barcode line."""
    return sum(min_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int:
    """Return the minimum instruction count for all lines joined as one."""
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    data = Path(path).read_text()
    print(part_one(data))
    print(part_two(data))
