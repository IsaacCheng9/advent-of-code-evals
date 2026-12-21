"""Solve Advent of Code 2026 Day 1: Dusty Shed."""

from collections import Counter
from math import prod
from pathlib import Path

INPUT_PATH = Path(__file__).resolve().parents[2] / "input.txt"
SUPPLY_TYPE_COUNT = 3


def rank_ids_by_frequency(text: str) -> list[int]:
    """Return the distinct container IDs, from most to least common."""
    counts = Counter(map(int, text.split()))
    return [container_id for container_id, _ in counts.most_common()]


def part_one(text: str) -> int:
    """Return the product of the three most common IDs."""
    return prod(rank_ids_by_frequency(text)[:SUPPLY_TYPE_COUNT])


def part_two(text: str) -> int:
    """Return the product of the three least common IDs."""
    return prod(rank_ids_by_frequency(text)[-SUPPLY_TYPE_COUNT:])


def main() -> None:
    """Print the answers for the puzzle input."""
    text = INPUT_PATH.read_text()
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
