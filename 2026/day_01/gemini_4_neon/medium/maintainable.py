"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
import math
from collections import Counter
from pathlib import Path

TARGET_ID_COUNT = 3


def _count_ids(text: str) -> Counter[int]:
    """Parse integer container IDs from puzzle input and count occurrences.

    Args:
        text: Raw puzzle input containing whitespace-separated integer IDs.

    Returns:
        Mapping of each container ID to its frequency in the input.
    """
    return Counter(int(token) for token in text.split())


def _extreme_frequency_product(
    counts: Counter[int],
    *,
    most_common: bool,
    limit: int = TARGET_ID_COUNT,
) -> int:
    """Multiply the IDs with the highest or lowest occurrence counts.

    Args:
        counts: Mapping of container IDs to their occurrence counts.
        most_common: Select the highest-frequency IDs when True, or the
            lowest-frequency IDs when False.
        limit: Number of distinct IDs to multiply together.

    Returns:
        Product of the selected container IDs.

    Raises:
        ValueError: If fewer than `limit` distinct container IDs are present.
    """
    if len(counts) < limit:
        raise ValueError(
            f"Expected at least {limit} distinct container IDs, got {len(counts)}."
        )
    selector = heapq.nlargest if most_common else heapq.nsmallest
    selected_ids = selector(limit, counts, key=counts.__getitem__)
    return math.prod(selected_ids)


def part_one(text: str) -> int:
    """Multiply together the three most common container IDs.

    Args:
        text: Raw puzzle input containing container IDs.

    Returns:
        Product of the three most frequent container IDs.
    """
    return _extreme_frequency_product(_count_ids(text), most_common=True)


def part_two(text: str) -> int:
    """Multiply together the three least common container IDs.

    Args:
        text: Raw puzzle input containing container IDs.

    Returns:
        Product of the three least frequent container IDs.
    """
    return _extreme_frequency_product(_count_ids(text), most_common=False)


def main() -> None:
    """Run both puzzle parts against the day's input file."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
