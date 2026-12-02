"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
from collections import Counter
from math import prod
from pathlib import Path

TARGET_COUNT = 3


def _count_ids(text: str) -> Counter[int]:
    """Count occurrences of each integer container ID in puzzle input.

    Args:
        text: Raw puzzle input containing whitespace-separated integer IDs.

    Returns:
        Mapping from each container ID to its occurrence count.

    Raises:
        ValueError: If any token is not a valid integer or fewer than
            ``TARGET_COUNT`` distinct IDs exist.
    """
    counts = Counter(map(int, text.split()))
    if len(counts) < TARGET_COUNT:
        raise ValueError(
            f"Expected at least {TARGET_COUNT} distinct IDs, got {len(counts)}"
        )
    return counts


def part_one(text: str) -> int:
    """Multiply the three most frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing whitespace-separated integer IDs.

    Returns:
        Product of the three most common container IDs.

    Raises:
        ValueError: If any token is not a valid integer or fewer than three
            distinct IDs exist.
    """
    counts = _count_ids(text)
    return prod(heapq.nlargest(TARGET_COUNT, counts, key=counts.__getitem__))


def part_two(text: str) -> int:
    """Multiply the three least frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing whitespace-separated integer IDs.

    Returns:
        Product of the three least common container IDs.

    Raises:
        ValueError: If any token is not a valid integer or fewer than three
            distinct IDs exist.
    """
    counts = _count_ids(text)
    return prod(heapq.nsmallest(TARGET_COUNT, counts, key=counts.__getitem__))


def main() -> None:
    """Read the Day 1 input file and print both puzzle answers."""
    input_path = Path(__file__).resolve().parent.parent / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
