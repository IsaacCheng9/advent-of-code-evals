"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
from collections import Counter
from math import prod
from pathlib import Path

TARGET_COUNT = 3


def _count_ids(text: str) -> Counter[int]:
    """Count occurrences of each whitespace-separated integer container ID."""
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Multiply the three most frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing integer container IDs.

    Returns:
        Product of the three most common container IDs.
    """
    counts = _count_ids(text)
    return prod(heapq.nlargest(TARGET_COUNT, counts, key=counts.__getitem__))


def part_two(text: str) -> int:
    """Multiply the three least frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing integer container IDs.

    Returns:
        Product of the three least common container IDs.
    """
    counts = _count_ids(text)
    return prod(heapq.nsmallest(TARGET_COUNT, counts, key=counts.__getitem__))


def _find_input_path() -> Path:
    """Locate input.txt in this script's directory or an ancestor directory."""
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "input.txt"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Could not locate input.txt in parent directories")


if __name__ == "__main__":
    puzzle_input = _find_input_path().read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
