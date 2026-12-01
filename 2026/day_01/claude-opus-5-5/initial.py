"""Advent of Code 2026 Day 1: Dusty Shed."""

import sys
from collections import Counter
from math import prod


def part_one(text: str) -> int | str:
    """Multiply together the three most frequently occurring IDs.

    Args:
        text: Puzzle input with one integer ID per line.

    Returns:
        The product of the three IDs with the highest occurrence counts.

    Raises:
        ValueError: If the third and fourth most common counts tie, making
            the top three ambiguous.
    """
    counts = Counter(int(line) for line in text.split())
    ranked = counts.most_common(4)
    if len(ranked) > 3 and ranked[2][1] == ranked[3][1]:
        raise ValueError(f"Ambiguous top three: {ranked}")
    return prod(value for value, _ in ranked[:3])


def part_two(text: str) -> int | str:
    """Multiply together the three least frequently occurring IDs.

    Args:
        text: Puzzle input with one integer ID per line.

    Returns:
        The product of the three IDs with the lowest occurrence counts.

    Raises:
        ValueError: If the third and fourth least common counts tie, making
            the bottom three ambiguous.
    """
    counts = Counter(int(line) for line in text.split())
    ranked = sorted(counts.items(), key=lambda item: item[1])
    if len(ranked) > 3 and ranked[2][1] == ranked[3][1]:
        raise ValueError(f"Ambiguous bottom three: {ranked[:4]}")
    return prod(value for value, _ in ranked[:3])


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
