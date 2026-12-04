"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path

UNKNOWN = "?"


def is_period(barcode: str, period: int) -> bool:
    """Return whether repeating `period` instructions can print the barcode.

    Positions that share a residue mod `period` are printed by the same
    instruction, so each residue class may hold at most one known colour.
    """
    for offset in range(period):
        colours = set(barcode[offset::period])
        colours.discard(UNKNOWN)
        if len(colours) > 1:
            return False
    return True


def min_period(barcode: str) -> int:
    """Return the fewest instructions that reproduce the barcode.

    The full length always works, so the search terminates. Invalid periods
    usually hit a conflict within the first few residue classes, which keeps
    this fast in practice despite the `O(n^2)` worst case.
    """
    return next(p for p in range(1, len(barcode) + 1) if is_period(barcode, p))


def part_one(text: str) -> int:
    """Sum the minimum instruction counts over every barcode line."""
    return sum(min_period(line) for line in text.split())


def part_two(text: str) -> int:
    """Find the minimum instruction count for the concatenated barcode."""
    return min_period("".join(text.split()))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    data = Path(path).read_text()
    print(part_one(data))
    print(part_two(data))
