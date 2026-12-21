"""Solve Advent of Code 2026 Day 1: Dusty Shed."""

from collections import Counter
from math import prod
from pathlib import Path

INPUT_PATH = Path(__file__).resolve().parents[2] / "input.txt"


def part_one(text: str) -> int | str:
    """Return the product of the three most common IDs."""
    counts = Counter(map(int, text.split()))
    return prod(container_id for container_id, _ in counts.most_common(3))


def part_two(text: str) -> int | str | None:
    """Return the product of the three least common IDs."""
    counts = Counter(map(int, text.split()))
    return prod(container_id for container_id, _ in counts.most_common()[-3:])


def main() -> None:
    """Print the answers for the puzzle input."""
    text = INPUT_PATH.read_text()
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
