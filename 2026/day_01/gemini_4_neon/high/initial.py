"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
from collections import Counter
from math import prod
from pathlib import Path


def _parse_ids(text: str) -> list[int]:
    """Parse newline-separated integer container IDs from puzzle input."""
    return [int(line) for line in text.splitlines() if line.strip()]


def part_one(text: str) -> int | str:
    """Multiply the three most frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing one integer ID per line.

    Returns:
        Product of the three most common IDs.
    """
    counts = Counter(_parse_ids(text))
    top_three = [item_id for item_id, _ in counts.most_common(3)]
    return prod(top_three)


def part_two(text: str) -> int | str:
    """Multiply the three least frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing one integer ID per line.

    Returns:
        Product of the three least common IDs.
    """
    counts = Counter(_parse_ids(text))
    bottom_three = heapq.nsmallest(3, counts, key=counts.__getitem__)
    return prod(bottom_three)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parent.parent / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
