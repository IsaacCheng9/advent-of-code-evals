"""Advent of Code 2026 Day 4: Perilous Pier."""

from pathlib import Path


def _has_period(barcode: str, period: int) -> bool:
    """Return whether a barcode can be produced by repeating a period.

    Offsets at or beyond len(barcode) - period cover at most one position, so
    they cannot contain conflicting colours.

    Args:
        barcode: Damaged barcode string containing colour codes and '?'.
        period: Candidate repeating instruction length.

    Returns:
        True if every residue class modulo period has at most one known colour.
    """
    for offset in range(min(period, len(barcode) - period)):
        known = barcode[offset::period].replace("?", "")
        if known and known.count(known[0]) != len(known):
            return False
    return True


def min_instructions(barcode: str) -> int:
    """Return the minimum repeating instruction length for a barcode.

    Args:
        barcode: Damaged barcode string containing colour codes and '?'.

    Returns:
        Shortest instruction sequence length that reproduces all known
        positions when repeated.
    """
    length = len(barcode)
    for period in range(1, length):
        if _has_period(barcode, period):
            return period
    return length


def part_one(text: str) -> int:
    """Compute the total minimum instructions required for all barcodes.

    Args:
        text: Puzzle input containing one barcode per line.

    Returns:
        Sum of minimum instruction lengths across all non-empty lines.
    """
    return sum(min_instructions(line) for line in text.split())


def part_two(text: str) -> int:
    """Compute the minimum instructions for the single concatenated barcode.

    Args:
        text: Puzzle input with newlines splitting a single barcode.

    Returns:
        Minimum instruction length after removing all whitespace.
    """
    return min_instructions("".join(text.split()))


def main() -> None:
    """Run Parts 1 and 2 on the puzzle input and print the results."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
