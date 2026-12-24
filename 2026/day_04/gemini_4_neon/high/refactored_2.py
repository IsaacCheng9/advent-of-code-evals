"""Advent of Code 2026 Day 4: Perilous Pier."""

from pathlib import Path

UNKNOWN = "?"


def _is_valid_period(barcode: str, period: int) -> bool:
    """Check whether all known colors agree within each residue class.

    Args:
        barcode: Trimmed barcode string containing color letters and '?'.
        period: Candidate repeating instruction length.

    Returns:
        True if no two known positions congruent modulo period have different
        colors.
    """
    for offset in range(period):
        known = barcode[offset::period].lstrip(UNKNOWN)
        # Strip the first known color and '?' from the left; any remaining
        # characters prove a second color conflicts in this residue class.
        if known and known.lstrip(known[0] + UNKNOWN):
            return False
    return True


def min_instructions(barcode: str) -> int:
    """Return the minimum repeating instruction length for a barcode.

    Args:
        barcode: Damaged barcode string containing color letters and '?'.

    Returns:
        Smallest positive period whose repeated pattern matches all known
        positions in barcode, or 0 if barcode is empty.
    """
    if not barcode:
        return 0

    # Leading and trailing '?' do not change relative distances between known
    # positions, so trimming them preserves the minimum period and tightens the
    # upper bound.
    trimmed = barcode.strip(UNKNOWN)
    if len(trimmed) <= 1:
        return 1

    for period in range(1, len(trimmed)):
        if _is_valid_period(trimmed, period):
            return period
    return len(trimmed)


def part_one(text: str) -> int:
    """Compute the total minimum instructions required for all barcodes.

    Args:
        text: Puzzle input with one barcode per whitespace-separated line.

    Returns:
        Sum of minimum instruction counts across all barcodes.
    """
    return sum(min_instructions(line) for line in text.split())


def part_two(text: str) -> int:
    """Compute the minimum instructions for the combined single barcode.

    Args:
        text: Puzzle input with whitespace splitting a single barcode.

    Returns:
        Minimum number of repeating instructions for the joined barcode.
    """
    return min_instructions("".join(text.split()))


def main() -> None:
    """Run both puzzle parts against the day's input file."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")


if __name__ == "__main__":
    main()
