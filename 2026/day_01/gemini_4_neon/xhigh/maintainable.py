"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
import math
from collections import Counter
from pathlib import Path

TARGET_ID_COUNT = 3
DEFAULT_INPUT_PATH = Path(__file__).resolve().parents[2] / "input.txt"


def _count_container_ids(text: str) -> Counter[int]:
    """Parse integer container IDs from raw puzzle input and count them."""
    return Counter(int(token) for token in text.split())


def _select_ids_by_frequency(
    counts: Counter[int],
    *,
    most_common: bool,
    count: int = TARGET_ID_COUNT,
) -> list[int]:
    """Select the most or least frequent container IDs.

    Use a bounded heap of size count so selection runs in O(u log k) time
    for u unique IDs and k = count.

    Args:
        counts: Mapping from container ID to occurrence count.
        most_common: Select highest-frequency IDs when True, or
            lowest-frequency IDs when False.
        count: Number of distinct container IDs to select.

    Returns:
        Selected container IDs ordered by frequency extremity.

    Raises:
        ValueError: If count is negative or counts has fewer than count
            distinct container IDs.
    """
    if count < 0:
        raise ValueError(f"Selection count must be non-negative, got {count}.")
    if len(counts) < count:
        raise ValueError(
            f"Expected at least {count} distinct container IDs, got {len(counts)}."
        )
    selector = heapq.nlargest if most_common else heapq.nsmallest
    return selector(count, counts, key=counts.__getitem__)


def part_one(text: str) -> int:
    """Multiply the three most frequent container IDs in the input.

    Args:
        text: Raw puzzle input containing one container ID per line.

    Returns:
        Product of the three most common container IDs.

    Raises:
        ValueError: If any token is not an integer or fewer than three
            distinct container IDs are present.
    """
    counts = _count_container_ids(text)
    return math.prod(_select_ids_by_frequency(counts, most_common=True))


def part_two(text: str) -> int:
    """Multiply the three least frequent container IDs in the input.

    Args:
        text: Raw puzzle input containing one container ID per line.

    Returns:
        Product of the three least common container IDs.

    Raises:
        ValueError: If any token is not an integer or fewer than three
            distinct container IDs are present.
    """
    counts = _count_container_ids(text)
    return math.prod(_select_ids_by_frequency(counts, most_common=False))


def main(input_path: Path = DEFAULT_INPUT_PATH) -> None:
    """Run both puzzle parts against the given input file.

    Args:
        input_path: Path to the puzzle input file.
    """
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
