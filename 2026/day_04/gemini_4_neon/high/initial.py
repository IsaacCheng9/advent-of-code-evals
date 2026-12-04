"""Advent of Code 2026 Day 4: Perilous Pier."""

from pathlib import Path


def min_instructions(barcode: str) -> int:
    """Return the minimum repeating instruction length for a barcode.

    Args:
        barcode: Damaged barcode string containing color letters and '?'.

    Returns:
        Smallest positive period whose repeated pattern matches all known
        positions in ``barcode``.
    """
    known = [(i, ch) for i, ch in enumerate(barcode) if ch != "?"]
    if len(known) <= 1:
        return 1

    for period in range(1, len(barcode) + 1):
        slots: dict[int, str] = {}
        for idx, ch in known:
            slot = idx % period
            existing = slots.get(slot)
            if existing is not None and existing != ch:
                break
            slots[slot] = ch
        else:
            return period

    return len(barcode)


def part_one(text: str) -> int:
    """Compute the total minimum instructions required for all barcodes.

    Args:
        text: Puzzle input with one barcode per line.

    Returns:
        Sum of minimum instruction counts across all non-empty lines.
    """
    return sum(
        min_instructions(line)
        for raw_line in text.splitlines()
        if (line := raw_line.strip())
    )


def part_two(text: str) -> int:
    """Compute the minimum instructions for the combined single barcode.

    Args:
        text: Puzzle input with whitespace splitting a single barcode.

    Returns:
        Minimum number of repeating instructions for the joined barcode.
    """
    barcode = "".join(text.split())
    return min_instructions(barcode)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
