"""Advent of Code 2026 Day 1: Dusty Shed."""

import sys
from collections import Counter
from heapq import nlargest, nsmallest
from math import prod

TOP_N = 3


def count_ids(text: str) -> Counter[int]:
    """Count how often each container ID appears in the puzzle input."""
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Multiply together the three most common IDs in the list."""
    counts = count_ids(text)
    return prod(nlargest(TOP_N, counts, key=counts.__getitem__))


def part_two(text: str) -> int:
    """Multiply together the three least common IDs in the list."""
    counts = count_ids(text)
    return prod(nsmallest(TOP_N, counts, key=counts.__getitem__))


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
