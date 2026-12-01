"""Advent of Code 2026 Day 1: Dusty Shed."""

import sys
from collections import Counter
from math import prod


def _ranked_counts(text: str) -> list[tuple[int, int]]:
    """Return (ID, count) pairs ordered from most to least common.

    Args:
        text: Puzzle input with one integer ID per line.

    Returns:
        Every distinct ID with its occurrence count, most common first.
    """
    return Counter(map(int, text.split())).most_common()


def _product_of_first_three(ranked: list[tuple[int, int]]) -> int:
    """Multiply the first three IDs of a frequency ranking.

    Ties inside the first three do not affect the product, so only a tie
    across the boundary between the third and fourth entries is ambiguous.

    Args:
        ranked: (ID, count) pairs ordered by count.

    Returns:
        The product of the first three IDs.

    Raises:
        ValueError: If the third and fourth entries share a count.
    """
    if len(ranked) > 3 and ranked[2][1] == ranked[3][1]:
        raise ValueError(f"Ambiguous selection at boundary: {ranked[:4]}")
    return prod(value for value, _ in ranked[:3])


def part_one(text: str) -> int:
    """Multiply together the three most frequently occurring IDs."""
    return _product_of_first_three(_ranked_counts(text))


def part_two(text: str) -> int:
    """Multiply together the three least frequently occurring IDs."""
    return _product_of_first_three(_ranked_counts(text)[::-1])


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
