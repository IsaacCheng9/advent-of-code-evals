"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path


def _min_instructions(barcode: str) -> int:
    """Return the minimum instruction count to reproduce a damaged barcode.

    A repeating sequence of length ``period`` matches ``barcode`` iff every
    residue class modulo ``period`` contains at most one distinct known color.
    Worst-case time complexity is O(n^2) for a barcode of length n.

    Args:
        barcode: Barcode string containing color letters and '?' wildcards.

    Returns:
        Fewest single-color instructions needed to print the barcode.
    """
    length = len(barcode)
    for period in range(1, length):
        valid = True
        for offset in range(period):
            color = ""
            for ch in barcode[offset::period]:
                if ch == "?":
                    continue
                if not color:
                    color = ch
                elif ch != color:
                    valid = False
                    break
            if not valid:
                break
        if valid:
            return period
    return length


def part_one(text: str) -> int | str:
    """Compute the total minimum instructions required for all barcodes.

    Args:
        text: Raw puzzle input with one barcode per line.

    Returns:
        Sum of minimum instruction counts across all non-empty barcode lines.
    """
    return sum(
        _min_instructions(line)
        for raw_line in text.splitlines()
        if (line := raw_line.strip())
    )


def part_two(text: str) -> int | str:
    """Compute the minimum instructions for the concatenated barcode.

    Args:
        text: Raw puzzle input containing a single barcode split by newlines.

    Returns:
        Fewest single-color instructions needed to print the full barcode.
    """
    return _min_instructions("".join(text.split()))


def main() -> None:
    """Read puzzle input and print both part solutions."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
