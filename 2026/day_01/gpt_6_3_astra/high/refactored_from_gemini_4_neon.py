"""Advent of Code 2026 Day 1: Dusty Shed."""

from collections import Counter
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path


def _count_ids(text: str) -> Counter[int]:
    """Count container IDs in order of first appearance to break ties."""
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Multiply the three most common container IDs.

    Args:
        text: Puzzle input with one integer ID per line.

    Returns:
        The product of the three most frequent IDs.
    """
    counts = _count_ids(text)
    return prod(nlargest(3, counts, key=counts.__getitem__))


def part_two(text: str) -> int:
    """Multiply the three least common container IDs.

    Args:
        text: Puzzle input with one integer ID per line.

    Returns:
        The product of the three least frequent IDs.
    """
    counts = _count_ids(text)
    return prod(nsmallest(3, counts, key=counts.__getitem__))


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
