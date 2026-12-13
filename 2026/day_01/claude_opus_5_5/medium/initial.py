"""Advent of Code 2026 Day 1: Dusty Shed."""

import sys
from collections import Counter
from math import prod


def part_one(text: str) -> int | str:
    """Multiply together the three most common IDs in the list."""
    counts = Counter(int(line) for line in text.split())
    return prod(id_ for id_, _ in counts.most_common(3))


def part_two(text: str) -> int | str:
    """Multiply together the three least common IDs in the list."""
    counts = Counter(int(line) for line in text.split())
    return prod(id_ for id_, _ in counts.most_common()[-3:])


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(part_one(data))
    print(part_two(data))
