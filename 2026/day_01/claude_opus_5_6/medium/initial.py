"""Solve Advent of Code 2026 Day 1."""

from collections import Counter
from math import prod
from pathlib import Path


def part_one(text: str) -> int | str:
    """Return the product of the three most common IDs."""
    counts = Counter(map(int, text.split()))
    return prod(id_ for id_, _ in counts.most_common(3))


def part_two(text: str) -> int | str:
    """Return the product of the three least common IDs."""
    counts = Counter(map(int, text.split()))
    return prod(sorted(counts, key=counts.__getitem__)[:3])


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
