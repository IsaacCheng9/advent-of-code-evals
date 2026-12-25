"""Solve Advent of Code 2026 Day 4: Perilous Pier."""

import sys
from pathlib import Path


def _has_conflict(colours: str) -> bool:
    """Check whether one instruction would need to print two known colours."""
    known = None
    for colour in colours:
        if colour == "?":
            continue
        if known is not None and colour != known:
            return True
        known = colour
    return False


def min_instructions(barcode: str) -> int:
    """Find the shortest repeating sequence that matches the known colours."""
    for length in range(1, len(barcode)):
        # Positions with the same remainder share one printer instruction.
        for offset in range(length):
            if _has_conflict(barcode[offset::length]):
                break
        else:
            return length

    return len(barcode)


def part_one(text: str) -> int:
    """Sum the minimum instruction counts for the individual barcodes."""
    return sum(min_instructions(barcode) for barcode in text.split())


def part_two(text: str) -> int:
    """Find the minimum instruction count for the combined barcode."""
    return min_instructions("".join(text.split()))


if __name__ == "__main__":
    default_path = Path(__file__).resolve().parents[2] / "input.txt"
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    puzzle_input = input_path.read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
