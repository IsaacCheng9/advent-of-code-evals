"""Advent of Code 2026 Day 4: Perilous Pier."""

import sys

WILDCARD = "?"


def _has_period(barcode: str, period: int) -> bool:
    """Return whether every slot modulo period requires at most one colour.

    Inspects each repeating instruction slot directly in O(n) worst-case time,
    short-circuiting on the first slot that contains two distinct colours.
    """
    for offset in range(period):
        expected: str | None = None
        for colour in barcode[offset::period]:
            if colour == WILDCARD:
                continue
            if expected is None:
                expected = colour
            elif colour != expected:
                return False
    return True


def _minimum_instructions(barcode: str) -> int:
    """Find the shortest repeating instruction length matching barcode.

    Leading and trailing wildcards cannot introduce conflicts and are covered
    by rotating any valid instruction sequence, so only the span between the
    first and last known colours determines the minimum period.
    """
    trimmed = barcode.strip(WILDCARD)
    length = len(trimmed)
    if length <= 1:
        return 1 if barcode else 0

    for period in range(1, length):
        if _has_period(trimmed, period):
            return period
    return length


def part_one(text: str) -> int:
    """Sum the minimum instruction counts across all barcodes in text.

    Args:
        text: Puzzle input with one barcode per line.

    Returns:
        Total minimum instructions required to reprint every barcode.
    """
    return sum(_minimum_instructions(line) for line in text.split())


def part_two(text: str) -> int:
    """Find the minimum instruction count for the joined barcode.

    Args:
        text: Puzzle input whose lines form a single split barcode.

    Returns:
        Minimum instructions required after removing all whitespace.
    """
    return _minimum_instructions("".join(text.split()))


if __name__ == "__main__":
    puzzle_input = sys.stdin.read()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
