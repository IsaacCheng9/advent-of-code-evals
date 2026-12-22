"""Solve Advent of Code 2026 Day 1: Dusty Shed."""

from collections import Counter
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path

INPUT_PATH = Path(__file__).parents[2] / "input.txt"
NUM_SELECTED_IDS = 3


def count_ids(text: str) -> Counter[int]:
    """Count how many containers are labelled with each ID."""
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Return the product of the three most common IDs."""
    counts = count_ids(text)
    return prod(nlargest(NUM_SELECTED_IDS, counts, key=counts.__getitem__))


def part_two(text: str) -> int:
    """Return the product of the three least common IDs."""
    counts = count_ids(text)
    return prod(nsmallest(NUM_SELECTED_IDS, counts, key=counts.__getitem__))


def main() -> None:
    """Print the answers for both parts."""
    text = INPUT_PATH.read_text()
    print(part_one(text))
    print(part_two(text))


if __name__ == "__main__":
    main()
