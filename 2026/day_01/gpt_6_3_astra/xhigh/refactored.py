"""Solve Advent of Code 2026 Day 1, Dusty Shed."""

import sys
from collections import Counter
from functools import lru_cache
from heapq import nlargest, nsmallest
from math import prod


@lru_cache(maxsize=1)
def _count_ids(text: str) -> Counter[int]:
    """Count numeric IDs once when both parts use the same inventory."""
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Multiply the three most common container IDs."""
    counts = _count_ids(text)
    return prod(nlargest(3, counts, key=counts.__getitem__))


def part_two(text: str) -> int:
    """Multiply the three least common container IDs."""
    counts = _count_ids(text)
    return prod(nsmallest(3, counts, key=counts.__getitem__))


if __name__ == "__main__":
    inventory = sys.stdin.read()
    print(part_one(inventory))
    print(part_two(inventory))
