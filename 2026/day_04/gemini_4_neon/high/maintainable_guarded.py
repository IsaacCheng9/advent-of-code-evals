"""Advent of Code 2026 Day 4: Perilous Pier."""

from pathlib import Path

UNKNOWN_COLOR = "?"


def parse_barcodes(text: str) -> list[str]:
    """Extract non-empty barcode strings from raw puzzle input.

    Args:
        text: Raw puzzle input containing whitespace-separated barcodes.

    Returns:
        Ordered list of stripped barcode strings.
    """
    return text.split()


def _has_period(barcode: str, period: int) -> bool:
    """Check whether a repeating instruction length can reproduce a barcode.

    A period is valid when every position sharing the same offset modulo
    ``period`` contains at most one distinct known color.

    Args:
        barcode: Damaged barcode string containing color letters and '?'.
        period: Positive candidate instruction sequence length.

    Returns:
        True if every residue class has at most one known color.
    """
    for offset in range(period):
        colors = barcode[offset::period].replace(UNKNOWN_COLOR, "")
        if len(colors) > 1 and colors.count(colors[0]) != len(colors):
            return False
    return True


def min_instructions(barcode: str) -> int:
    """Find the fewest repeating instructions needed to print a barcode.

    Args:
        barcode: Damaged barcode string containing color letters and '?'.

    Returns:
        Smallest positive period whose repeated pattern matches all known
        positions in ``barcode``, or 0 if ``barcode`` is empty.
    """
    if not barcode:
        return 0

    for period in range(1, len(barcode)):
        if _has_period(barcode, period):
            return period

    return len(barcode)


def part_one(text: str) -> int:
    """Compute the total minimum instructions across all individual barcodes.

    Args:
        text: Puzzle input with one barcode per line.

    Returns:
        Sum of minimum instruction counts across all non-empty barcodes.
    """
    return sum(min_instructions(barcode) for barcode in parse_barcodes(text))


def part_two(text: str) -> int:
    """Compute the minimum instructions for the single combined barcode.

    Args:
        text: Puzzle input with whitespace splitting a single barcode.

    Returns:
        Minimum number of repeating instructions for the joined barcode.
    """
    return min_instructions("".join(parse_barcodes(text)))


def _default_input_path() -> Path:
    """Resolve the puzzle input path relative to this script."""
    sibling = Path(__file__).resolve().with_name("input.txt")
    if sibling.is_file():
        return sibling
    return Path(__file__).resolve().parents[2] / "input.txt"


def main() -> None:
    """Read the puzzle input and print answers for both parts."""
    puzzle_text = _default_input_path().read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")


if __name__ == "__main__":
    main()
