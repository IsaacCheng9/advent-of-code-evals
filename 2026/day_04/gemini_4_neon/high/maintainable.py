"""Advent of Code 2026 Day 4: Perilous Pier."""

from collections.abc import Sequence
from pathlib import Path

ILLEGIBLE = "?"


def _is_valid_period(
    known_positions: Sequence[tuple[int, str]],
    period: int,
) -> bool:
    """Return whether a repeating period matches all known positions.

    A repeating instruction sequence of length ``period`` reproduces a
    barcode if and only if every legible position with the same index
    modulo ``period`` specifies the same color.

    Args:
        known_positions: ``(index, color)`` pairs for legible positions.
        period: Candidate repeating instruction length.

    Returns:
        True if no two legible positions conflict modulo ``period``.
    """
    pattern: dict[int, str] = {}
    for index, color in known_positions:
        offset = index % period
        required_color = pattern.get(offset)
        if required_color is None:
            pattern[offset] = color
        elif required_color != color:
            return False
    return True


def min_instructions(barcode: str) -> int:
    """Return the fewest repeating instructions needed to print a barcode.

    Args:
        barcode: Damaged barcode string of color letters and ``'?'``
            wildcards.

    Returns:
        Smallest positive period whose repeated pattern matches every
        legible position in ``barcode``, or ``0`` for an empty barcode.
    """
    if not barcode:
        return 0

    known_positions = [
        (index, color) for index, color in enumerate(barcode) if color != ILLEGIBLE
    ]

    # A period equal to the barcode length always succeeds because every
    # index maps to a distinct offset.
    for period in range(1, len(barcode)):
        if _is_valid_period(known_positions, period):
            return period
    return len(barcode)


def _parse_barcodes(text: str) -> list[str]:
    """Split puzzle input into stripped, non-empty barcode lines."""
    return [line for raw_line in text.splitlines() if (line := raw_line.strip())]


def part_one(text: str) -> int:
    """Return the total minimum instructions across all individual barcodes.

    Args:
        text: Puzzle input with one damaged barcode per line.

    Returns:
        Sum of minimum instruction counts across all non-empty lines.
    """
    return sum(min_instructions(barcode) for barcode in _parse_barcodes(text))


def part_two(text: str) -> int:
    """Return the minimum instructions for the concatenated single barcode.

    Args:
        text: Puzzle input with whitespace splitting one damaged barcode.

    Returns:
        Minimum number of repeating instructions for the joined barcode.
    """
    return min_instructions("".join(text.split()))


def main(input_path: Path | None = None) -> None:
    """Read the puzzle input and print both part solutions.

    Args:
        input_path: Path to the puzzle input file. Defaults to
            ``input.txt`` in the day directory.
    """
    path = (
        input_path
        if input_path is not None
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    puzzle_text = path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")


if __name__ == "__main__":
    main()
