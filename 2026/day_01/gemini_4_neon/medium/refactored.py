"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
import math
from collections import Counter
from pathlib import Path

TARGET_COUNT = 3


def _count_ids(text: str) -> Counter[int]:
    """Count occurrences of integer container IDs in puzzle input text.

    Args:
        text: Raw puzzle input containing whitespace-separated integer IDs.

    Returns:
        Frequency map from container ID to occurrence count.
    """
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Multiply the three most common container IDs.

    Args:
        text: Raw puzzle input containing container IDs.

    Returns:
        Product of the three most frequent IDs.
    """
    counts = _count_ids(text)
    return math.prod(heapq.nlargest(TARGET_COUNT, counts, key=counts.__getitem__))


def part_two(text: str) -> int:
    """Multiply the three least common container IDs.

    Args:
        text: Raw puzzle input containing container IDs.

    Returns:
        Product of the three least frequent IDs.
    """
    counts = _count_ids(text)
    return math.prod(heapq.nsmallest(TARGET_COUNT, counts, key=counts.__getitem__))


def main() -> None:
    """Run both parts against the day's puzzle input."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
