"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
import math
from collections import Counter
from pathlib import Path

_TARGET_ID_COUNT = 3


def _count_ids(text: str) -> Counter[int]:
    """Count integer container IDs from whitespace-separated puzzle input.

    Args:
        text: Raw puzzle input containing one container ID per line.

    Returns:
        Frequency map of parsed integer container IDs.

    Raises:
        ValueError: If any token is not a valid integer or fewer than three
            distinct container IDs are present.
    """
    counts = Counter(map(int, text.split()))
    if len(counts) < _TARGET_ID_COUNT:
        raise ValueError(
            f"Expected at least {_TARGET_ID_COUNT} distinct container IDs, "
            f"got {len(counts)}."
        )
    return counts


def part_one(text: str) -> int:
    """Multiply the three most frequent container IDs in the input.

    Selects the top IDs with a bounded heap in O(n + k) time for n tokens and
    k distinct IDs.

    Args:
        text: Raw puzzle input containing one container ID per line.

    Returns:
        Product of the three most common container IDs.

    Raises:
        ValueError: If fewer than three distinct container IDs are present.
    """
    counts = _count_ids(text)
    return math.prod(heapq.nlargest(_TARGET_ID_COUNT, counts, key=counts.__getitem__))


def part_two(text: str) -> int:
    """Multiply the three least frequent container IDs in the input.

    Selects the bottom IDs with a bounded heap in O(n + k) time for n tokens
    and k distinct IDs, avoiding a full O(k log k) sort.

    Args:
        text: Raw puzzle input containing one container ID per line.

    Returns:
        Product of the three least common container IDs.

    Raises:
        ValueError: If fewer than three distinct container IDs are present.
    """
    counts = _count_ids(text)
    return math.prod(heapq.nsmallest(_TARGET_ID_COUNT, counts, key=counts.__getitem__))


def main() -> None:
    """Run both puzzle parts against the day's input file."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
