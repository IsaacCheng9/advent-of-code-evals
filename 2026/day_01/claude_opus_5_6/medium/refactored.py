"""Solve Advent of Code 2026 Day 1: Dusty Shed."""

from collections import Counter
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path

NUM_IDS = 3


def part_one(text: str) -> int:
    """Return the product of the three most common IDs."""
    counts = Counter(text.split())
    return prod(map(int, nlargest(NUM_IDS, counts, key=counts.__getitem__)))


def part_two(text: str) -> int:
    """Return the product of the three least common IDs."""
    counts = Counter(text.split())
    return prod(map(int, nsmallest(NUM_IDS, counts, key=counts.__getitem__)))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(puzzle_input))
    print(part_two(puzzle_input))
