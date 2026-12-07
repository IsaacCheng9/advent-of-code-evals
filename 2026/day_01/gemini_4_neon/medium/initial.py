"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
import math
from collections import Counter
from pathlib import Path


def _parse_ids(text: str) -> list[int]:
    """Parse integer container IDs from puzzle input text.

    Args:
        text: Raw puzzle input containing one ID per line.

    Returns:
        List of parsed integer IDs.
    """
    return [int(token) for token in text.split()]


def part_one(text: str) -> int | str:
    """Multiply together the three most common container IDs.

    Args:
        text: Raw puzzle input containing container IDs.

    Returns:
        Product of the three most frequent IDs.
    """
    counts = Counter(_parse_ids(text))
    top_three = [item_id for item_id, _ in counts.most_common(3)]
    return math.prod(top_three)


def part_two(text: str) -> int | str:
    """Multiply together the three least common container IDs.

    Args:
        text: Raw puzzle input containing container IDs.

    Returns:
        Product of the three least frequent IDs.
    """
    counts = Counter(_parse_ids(text))
    bottom_three = heapq.nsmallest(3, counts, key=counts.__getitem__)
    return math.prod(bottom_three)


def main() -> None:
    """Run solutions against the day's puzzle input."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
