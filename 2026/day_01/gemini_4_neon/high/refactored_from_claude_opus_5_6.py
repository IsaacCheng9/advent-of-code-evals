"""Solve Advent of Code 2026 Day 1: Dusty Shed."""

import sys
from collections import Counter
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path

TARGET_COUNT = 3


def _count_ids(text: str) -> Counter[int]:
    """Count occurrences of each integer container ID in puzzle input."""
    counts = Counter(map(int, text.split()))
    if len(counts) < TARGET_COUNT:
        msg = f"Expected at least {TARGET_COUNT} unique IDs, got {len(counts)}"
        raise ValueError(msg)
    return counts


def _product_by_frequency(counts: Counter[int], *, most_common: bool) -> int:
    """Multiply the three most or least frequent IDs in O(u) time."""
    select = nlargest if most_common else nsmallest
    return prod(select(TARGET_COUNT, counts, key=counts.__getitem__))


def part_one(text: str) -> int:
    """Return the product of the three most common container IDs.

    Args:
        text: Whitespace-separated integer container IDs.

    Returns:
        Product of the three IDs appearing most often.

    Raises:
        ValueError: If fewer than three unique IDs are present.
    """
    return _product_by_frequency(_count_ids(text), most_common=True)


def part_two(text: str) -> int:
    """Return the product of the three least common container IDs.

    Args:
        text: Whitespace-separated integer container IDs.

    Returns:
        Product of the three IDs appearing least often.

    Raises:
        ValueError: If fewer than three unique IDs are present.
    """
    return _product_by_frequency(_count_ids(text), most_common=False)


def main(input_path: Path | None = None) -> None:
    """Read puzzle input and print the solutions for both parts.

    Args:
        input_path: Optional path to the puzzle input file. Defaults to
            input.txt alongside this script.
    """
    path = input_path or Path(__file__).with_name("input.txt")
    counts = _count_ids(path.read_text(encoding="utf-8"))
    print(f"Part 1: {_product_by_frequency(counts, most_common=True)}")
    print(f"Part 2: {_product_by_frequency(counts, most_common=False)}")


if __name__ == "__main__":
    cli_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    main(cli_path)
