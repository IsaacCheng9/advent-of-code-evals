"""Advent of Code 2026 Day 1: Dusty Shed."""

from collections import Counter
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path


def part_one(text: str) -> int:
    """Return the product of the three most common container IDs."""
    # Count IDs as strings so that only the three selected need converting.
    counts = Counter(text.split())
    return prod(map(int, nlargest(3, counts, key=counts.__getitem__)))


def part_two(text: str) -> int:
    """Return the product of the three least common container IDs."""
    counts = Counter(text.split())
    return prod(map(int, nsmallest(3, counts, key=counts.__getitem__)))


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parent.parent / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
