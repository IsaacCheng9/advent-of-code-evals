"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
from collections import Counter
from math import prod
from pathlib import Path

TARGET_ID_COUNT = 3


def _count_container_ids(text: str) -> Counter[int]:
    """Parse whitespace-separated container IDs and count occurrences."""
    return Counter(map(int, text.split()))


def _product_by_frequency(text: str, *, most_common: bool) -> int:
    """Multiply the most or least frequent container IDs.

    Args:
        text: Raw puzzle input containing one integer ID per line.
        most_common: Select the highest-frequency IDs when True, or the
            lowest-frequency IDs when False.

    Returns:
        Product of the selected container IDs.

    Raises:
        ValueError: If fewer than TARGET_ID_COUNT distinct IDs are present.
    """
    counts = _count_container_ids(text)
    if len(counts) < TARGET_ID_COUNT:
        raise ValueError(
            f"Expected at least {TARGET_ID_COUNT} distinct IDs, got {len(counts)}."
        )
    selector = heapq.nlargest if most_common else heapq.nsmallest
    selected_ids = selector(TARGET_ID_COUNT, counts, key=counts.__getitem__)
    return prod(selected_ids)


def part_one(text: str) -> int:
    """Multiply the three most frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing one integer ID per line.

    Returns:
        Product of the three most common IDs.
    """
    return _product_by_frequency(text, most_common=True)


def part_two(text: str) -> int:
    """Multiply the three least frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing one integer ID per line.

    Returns:
        Product of the three least common IDs.
    """
    return _product_by_frequency(text, most_common=False)


def main() -> None:
    """Read the puzzle input file and print answers for both parts."""
    input_path = Path(__file__).resolve().with_name("input.txt")
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
