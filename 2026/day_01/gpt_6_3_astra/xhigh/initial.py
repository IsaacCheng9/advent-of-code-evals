"""Solve Advent of Code 2026 Day 1, Dusty Shed."""

import sys
from collections import Counter
from heapq import nsmallest
from math import prod


def part_one(text: str) -> int | str:
    """Multiply the three most common container IDs in the inventory."""
    counts = Counter(map(int, text.split()))
    return prod(container_id for container_id, _ in counts.most_common(3))


def part_two(text: str) -> int | str:
    """Multiply the three least common container IDs in the inventory."""
    counts = Counter(map(int, text.split()))
    return prod(nsmallest(3, counts, key=counts.__getitem__))


if __name__ == "__main__":
    inventory = sys.stdin.read()
    print(part_one(inventory))
    print(part_two(inventory))
