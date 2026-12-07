"""Advent of Code 2026 Day 1: Dusty Shed."""

import sys
from collections import Counter
from math import prod
from pathlib import Path


def part_one(text: str) -> int | str:
    """Multiply together the three most frequently occurring IDs.

    Args:
        text: Puzzle input with one integer ID per line.

    Returns:
        The product of the three most common IDs.

    Raises:
        ValueError: If the third and fourth most common IDs are tied, which
            would make the answer ambiguous.
    """
    counts = Counter(int(line) for line in text.split())
    top = counts.most_common(4)
    if len(top) == 4 and top[2][1] == top[3][1]:
        raise ValueError(f"Ambiguous top three IDs: {top}")
    return prod(id_ for id_, _ in top[:3])


def part_two(text: str) -> int | str:
    """Multiply together the three least frequently occurring IDs.

    Args:
        text: Puzzle input with one integer ID per line.

    Returns:
        The product of the three least common IDs.

    Raises:
        ValueError: If the third and fourth least common IDs are tied, which
            would make the answer ambiguous.
    """
    counts = Counter(int(line) for line in text.split())
    bottom = sorted(counts.items(), key=lambda item: item[1])[:4]
    if len(bottom) == 4 and bottom[2][1] == bottom[3][1]:
        raise ValueError(f"Ambiguous bottom three IDs: {bottom}")
    return prod(id_ for id_, _ in bottom[:3])


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else (Path(__file__).resolve().parents[2] / "input.txt")
    )
    data = path.read_text()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
