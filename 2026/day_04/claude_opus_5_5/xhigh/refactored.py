"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from collections import Counter
from pathlib import Path

UNKNOWN = "?"


def is_period(barcode: str, period: int) -> bool:
    """Return whether repeating `period` instructions can print the barcode.

    Instruction i prints every position congruent to i mod `period`, so each
    such residue class may hold at most one distinct legible colour.

    Args:
        barcode: Barcode of colour letters, with '?' for illegible positions.
        period: Number of instructions given to the printer.

    Returns:
        True if every residue class has at most one legible colour.
    """
    for start in range(period):
        colours = set(barcode[start::period])
        colours.discard(UNKNOWN)
        if len(colours) > 1:
            return False
    return True


def min_period(barcode: str) -> int:
    """Return the fewest instructions that reprint the barcode.

    A period equal to the barcode length always works, since every residue
    class then holds one position, so only shorter periods are tested.

    Args:
        barcode: Barcode of colour letters, with '?' for illegible positions.

    Returns:
        The minimum number of printer instructions.
    """
    for period in range(1, len(barcode)):
        if is_period(barcode, period):
            return period
    return len(barcode)


def part_one(text: str) -> int:
    """Sum the minimum instruction counts over every barcode line."""
    # Short barcodes repeat often, so solve each distinct one only once.
    counts = Counter(text.split())
    return sum(count * min_period(barcode) for barcode, count in counts.items())


def part_two(text: str) -> int:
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
