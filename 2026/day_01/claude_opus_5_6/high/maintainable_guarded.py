"""Solve Advent of Code 2026 Day 1: Dusty Shed."""

from collections import Counter
from heapq import nsmallest
from math import prod
from pathlib import Path

NUM_ITEM_TYPES = 3


def count_ids(text: str) -> Counter[int]:
    """Count how many containers are labelled with each ID."""
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Return the product of the three most common IDs."""
    counts = count_ids(text)
    return prod(item_id for item_id, _ in counts.most_common(NUM_ITEM_TYPES))


def part_two(text: str) -> int:
    """Return the product of the three least common IDs."""
    counts = count_ids(text)
    return prod(nsmallest(NUM_ITEM_TYPES, counts, key=counts.__getitem__))


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
