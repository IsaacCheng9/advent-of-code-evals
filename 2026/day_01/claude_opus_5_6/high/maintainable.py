"""Solve Advent of Code 2026 Day 1: Dusty Shed."""

from collections import Counter
from math import prod
from pathlib import Path

INPUT_PATH = Path(__file__).parents[2] / "input.txt"
NUM_IDS_TO_FIND = 3


def rank_ids_by_frequency(text: str) -> list[int]:
    """Return the distinct container IDs, ordered from most to least common."""
    container_ids = map(int, text.split())
    return [container_id for container_id, _ in Counter(container_ids).most_common()]


def part_one(text: str) -> int:
    """Return the product of the three most common IDs."""
    return prod(rank_ids_by_frequency(text)[:NUM_IDS_TO_FIND])


def part_two(text: str) -> int:
    """Return the product of the three least common IDs."""
    return prod(rank_ids_by_frequency(text)[-NUM_IDS_TO_FIND:])


def main() -> None:
    """Print the answers for the puzzle input."""
    puzzle_input = INPUT_PATH.read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
