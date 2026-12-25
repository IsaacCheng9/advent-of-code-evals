"""Solve Advent of Code 2026 Day 1: Dusty Shed."""

from collections import Counter
from functools import lru_cache
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path


@lru_cache(maxsize=1)
def _count_ids(text: str) -> Counter[int]:
    """Share the latest input's frequency table between both parts."""
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Return the product of the three most common IDs."""
    counts = _count_ids(text)
    return prod(nlargest(3, counts, key=counts.__getitem__))


def part_two(text: str) -> int:
    """Return the product of the three least common IDs."""
    counts = _count_ids(text)
    return prod(nsmallest(3, counts, key=counts.__getitem__))


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input.txt")
    if not input_path.is_file():
        input_path = Path(__file__).parents[2] / "input.txt"
    puzzle_input = input_path.read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
