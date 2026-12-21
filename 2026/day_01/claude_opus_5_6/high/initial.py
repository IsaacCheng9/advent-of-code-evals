"""Solve Advent of Code 2026 Day 1: Dusty Shed."""

from collections import Counter
from math import prod
from pathlib import Path


def part_one(text: str) -> int:
    """Return the product of the three most common IDs."""
    counts = Counter(map(int, text.split()))
    return prod(item_id for item_id, _ in counts.most_common(3))


def part_two(text: str) -> int:
    """Return the product of the three least common IDs."""
    counts = Counter(map(int, text.split()))
    return prod(sorted(counts, key=counts.__getitem__)[:3])


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
