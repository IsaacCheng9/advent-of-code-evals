"""Advent of Code 2026 Day 4: Perilous Pier."""

from pathlib import Path

WILDCARD = "?"


def _is_valid_period(barcode: str, period: int) -> bool:
    """Return whether ``barcode`` can be printed with the given period.

    Offsets at or beyond ``len(barcode) - period`` appear only once and
    cannot conflict, so only earlier residue classes are checked.

    Args:
        barcode: Trimmed barcode string containing color letters and '?'.
        period: Candidate repeating instruction length.

    Returns:
        True if every repeating instruction slot contains at most one known
        color.
    """
    limit = min(period, len(barcode) - period)
    for offset in range(limit):
        colors = set(barcode[offset::period])
        colors.discard(WILDCARD)
        if len(colors) > 1:
            return False
    return True


def min_instructions(barcode: str) -> int:
    """Return the minimum repeating instruction length for a barcode.

    Leading and trailing wildcards do not constrain any period, so they are
    stripped before testing candidate periods.

    Args:
        barcode: Damaged barcode string containing color letters and '?'.

    Returns:
        Smallest positive period whose repeated pattern matches all known
        positions in ``barcode``.
    """
    trimmed = barcode.strip(WILDCARD)
    length = len(trimmed)
    if length <= 1:
        return 1

    for period in range(1, length):
        if _is_valid_period(trimmed, period):
            return period
    return length


def part_one(text: str) -> int:
    """Compute the total minimum instructions required for all barcodes.

    Args:
        text: Puzzle input with one barcode per line.

    Returns:
        Sum of minimum instruction counts across all barcodes.
    """
    return sum(min_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int:
    """Compute the minimum instructions for the combined single barcode.

    Args:
        text: Puzzle input with whitespace splitting a single barcode.

    Returns:
        Minimum number of repeating instructions for the joined barcode.
    """
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
