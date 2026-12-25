"""Advent of Code 2026 Day 1: Dusty Shed."""

import sys
from collections import Counter
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path

TARGET_ID_COUNT = 3


def _multiply_by_frequency(text: str, *, most_common: bool) -> int:
    """Multiply the three most or least frequent container IDs.

    Counts integer IDs in O(n) time and selects the top or bottom
    TARGET_ID_COUNT keys via a fixed-size heap in O(u) time for u unique IDs.
    """
    counts = Counter(map(int, text.split()))
    if len(counts) < TARGET_ID_COUNT:
        raise ValueError(
            f"Expected at least {TARGET_ID_COUNT} distinct container IDs, "
            f"got {len(counts)}."
        )
    select = nlargest if most_common else nsmallest
    return prod(select(TARGET_ID_COUNT, counts, key=counts.__getitem__))


def part_one(text: str) -> int:
    """Multiply the three most frequent container IDs.

    Args:
        text: Puzzle input containing whitespace-separated container IDs.

    Returns:
        Product of the three container IDs that appear most often.

    Raises:
        ValueError: If fewer than three distinct container IDs are present.
    """
    return _multiply_by_frequency(text, most_common=True)


def part_two(text: str) -> int:
    """Multiply the three least frequent container IDs.

    Args:
        text: Puzzle input containing whitespace-separated container IDs.

    Returns:
        Product of the three container IDs that appear least often.

    Raises:
        ValueError: If fewer than three distinct container IDs are present.
    """
    return _multiply_by_frequency(text, most_common=False)


def main() -> None:
    """Read puzzle input and print the answers for both parts."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("input.txt")
    )
    text = input_path.read_text(encoding="utf-8")
    print(part_one(text))
    print(part_two(text))


if __name__ == "__main__":
    main()
