"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path

UNKNOWN_COLOR = "?"


def _parse_barcodes(text: str) -> list[str]:
    """Extract non-empty barcode lines from raw puzzle input.

    Args:
        text: Raw puzzle input with one barcode segment per line.

    Returns:
        Stripped, non-empty barcode strings in input order.
    """
    return [stripped for line in text.splitlines() if (stripped := line.strip())]


def _matches_period(barcode: str, period: int) -> bool:
    """Return whether ``period`` instructions can print ``barcode``.

    Each instruction at ``offset`` prints positions ``offset, offset + period,
    ...``, so a candidate period works iff every residue slice contains at most
    one distinct known color.

    Args:
        barcode: Barcode string containing color letters and '?' placeholders.
        period: Candidate number of repeating printer instructions.

    Returns:
        True if every residue class modulo ``period`` has a consistent color.
    """
    for offset in range(period):
        known_colors = set(barcode[offset::period])
        known_colors.discard(UNKNOWN_COLOR)
        if len(known_colors) > 1:
            return False
    return True


def _min_instructions(barcode: str) -> int:
    """Return the fewest instructions needed to print a damaged barcode.

    Tests candidate periods from 1 up to ``len(barcode) - 1``; a period equal
    to ``len(barcode)`` always succeeds because each position has its own
    instruction. Worst-case time complexity is O(n^2) for length n.

    Args:
        barcode: Barcode string containing color letters and '?' placeholders.

    Returns:
        Minimum number of single-color printer instructions required.
    """
    for period in range(1, len(barcode)):
        if _matches_period(barcode, period):
            return period
    return len(barcode)


def part_one(text: str) -> int:
    """Compute the total minimum instructions required for all barcodes.

    Args:
        text: Raw puzzle input with one barcode per line.

    Returns:
        Sum of minimum instruction counts across all non-empty barcode lines.
    """
    return sum(_min_instructions(barcode) for barcode in _parse_barcodes(text))


def part_two(text: str) -> int:
    """Compute the minimum instructions for the concatenated barcode.

    Args:
        text: Raw puzzle input containing a single barcode split by newlines.

    Returns:
        Fewest single-color instructions needed to print the full barcode.
    """
    return _min_instructions("".join(_parse_barcodes(text)))


def main() -> None:
    """Read puzzle input and print both part solutions."""
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])
    else:
        input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
