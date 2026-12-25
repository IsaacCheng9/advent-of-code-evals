"""Advent of Code 2026 Day 4: Perilous Pier."""

from pathlib import Path


def min_instructions(barcode: str) -> int:
    """Find the shortest repeating pattern consistent with the known colours.

    Args:
        barcode: A sequence of colour letters and '?' wildcards.

    Returns:
        The smallest positive period, even if the last repeat is incomplete.
    """
    for period in range(1, len(barcode)):
        for offset in range(period):
            # Group positions printed by the same instruction, skipping damage.
            colours = barcode[offset::period].replace("?", "")
            if colours and colours.count(colours[0]) != len(colours):
                break
        else:
            return period

    return max(1, len(barcode))


def part_one(text: str) -> int:
    """Sum the minimum instruction counts for independent barcodes.

    Args:
        text: Puzzle input with one barcode per line.

    Returns:
        The total number of instructions across all non-empty lines.
    """
    return sum(map(min_instructions, text.split()))


def part_two(text: str) -> int:
    """Find the minimum instruction count for the combined barcode.

    Args:
        text: Puzzle input with whitespace splitting a single barcode.

    Returns:
        The shortest pattern length after removing whitespace.
    """
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    puzzle_text = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
