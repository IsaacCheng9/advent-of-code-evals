"""Solve Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from collections import Counter
from pathlib import Path

UNKNOWN = "?"


def _has_period(barcode: str, period: int) -> bool:
    """Check whether a barcode can be formed by repeating a given period.

    A period is valid when every residue class modulo ``period`` contains at
    most one distinct known color. Residue classes starting at or after
    ``len(barcode) - period`` contain only a single character and can never
    conflict, so they are skipped.

    Args:
        barcode: Barcode string containing color letters and '?' wildcards.
        period: Candidate repeating instruction length (1 <= period < len).

    Returns:
        True if the barcode is consistent with ``period``, False otherwise.
    """
    for start in range(min(period, len(barcode) - period)):
        color: str | None = None
        for ch in barcode[start::period]:
            if ch == UNKNOWN:
                continue
            if color is None:
                color = ch
            elif ch != color:
                return False
    return True


def min_instructions(barcode: str) -> int:
    """Find the shortest repeating instruction length for a barcode.

    Args:
        barcode: Barcode string containing color letters and '?' wildcards.

    Returns:
        Minimum number of instructions needed to reproduce ``barcode``.
    """
    length = len(barcode)
    for period in range(1, length):
        if _has_period(barcode, period):
            return period
    return length


def part_one(text: str) -> int:
    """Compute the total instructions needed to reprint every barcode.

    Args:
        text: Puzzle input with one barcode per line.

    Returns:
        Sum of minimum instruction counts across all barcodes.
    """
    return sum(
        count * min_instructions(barcode)
        for barcode, count in Counter(text.split()).items()
    )


def part_two(text: str) -> int:
    """Compute the instructions needed to print all lines as one barcode.

    Args:
        text: Puzzle input whose non-whitespace lines form a single barcode.

    Returns:
        Minimum instruction count for the concatenated barcode.
    """
    return min_instructions("".join(text.split()))


def _default_input_path() -> Path:
    """Resolve the default input path near this script."""
    here = Path(__file__).resolve()
    local_input = here.with_name("input.txt")
    if local_input.is_file():
        return local_input
    return here.parents[min(2, len(here.parents) - 1)] / "input.txt"


def main(argv: list[str] | None = None) -> None:
    """Read puzzle input and print solutions for both parts.

    Args:
        argv: Optional CLI argument list; uses ``sys.argv[1:]`` when omitted.
    """
    args = sys.argv[1:] if argv is None else argv
    input_path = Path(args[0]) if args else _default_input_path()
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
