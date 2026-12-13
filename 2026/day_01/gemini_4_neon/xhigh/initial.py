"""Advent of Code 2026 Day 1: Dusty Shed."""

import math
from collections import Counter
from pathlib import Path


def _parse_ids(text: str) -> list[int]:
    """Parse integer container IDs from the puzzle input."""
    return [int(token) for token in text.split()]


def part_one(text: str) -> int | str:
    """Multiply the three most frequent container IDs in the input.

    Args:
        text: Raw puzzle input containing one container ID per line.

    Returns:
        Product of the three most common container IDs.
    """
    counts = Counter(_parse_ids(text))
    return math.prod(item_id for item_id, _ in counts.most_common(3))


def part_two(text: str) -> int | str:
    """Multiply the three least frequent container IDs in the input.

    Args:
        text: Raw puzzle input containing one container ID per line.

    Returns:
        Product of the three least common container IDs.
    """
    counts = Counter(_parse_ids(text))
    return math.prod(item_id for item_id, _ in counts.most_common()[-3:])


def main() -> None:
    """Run solutions against the day's puzzle input."""
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
