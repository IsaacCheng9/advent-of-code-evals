"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
from collections import Counter
from math import prod
from operator import itemgetter
from pathlib import Path

TARGET_ID_COUNT = 3
DEFAULT_INPUT_PATH = Path(__file__).resolve().parents[2] / "input.txt"


def _count_container_ids(text: str) -> Counter[int]:
    """Count occurrences of each integer container ID in the input.

    Args:
        text: Raw puzzle input containing one integer ID per line.

    Returns:
        Mapping from container ID to its occurrence count.
    """
    return Counter(int(line) for line in text.splitlines() if line.strip())


def _product_of_ranked_ids(
    text: str,
    *,
    most_common: bool,
    count: int = TARGET_ID_COUNT,
) -> int:
    """Multiply the most or least frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing one integer ID per line.
        most_common: Select highest-frequency IDs when True, or
            lowest-frequency IDs when False.
        count: Number of distinct container IDs to select and multiply.

    Returns:
        Product of the selected container IDs.

    Raises:
        ValueError: If fewer than ``count`` distinct IDs are present.
    """
    counts = _count_container_ids(text)
    if len(counts) < count:
        msg = f"Expected at least {count} distinct container IDs, found {len(counts)}"
        raise ValueError(msg)

    select = heapq.nlargest if most_common else heapq.nsmallest
    selected = select(count, counts.items(), key=itemgetter(1))
    return prod(container_id for container_id, _ in selected)


def part_one(text: str) -> int:
    """Multiply the three most frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing one integer ID per line.

    Returns:
        Product of the three most common container IDs.
    """
    return _product_of_ranked_ids(text, most_common=True)


def part_two(text: str) -> int:
    """Multiply the three least frequently occurring container IDs.

    Args:
        text: Raw puzzle input containing one integer ID per line.

    Returns:
        Product of the three least common container IDs.
    """
    return _product_of_ranked_ids(text, most_common=False)


def main(input_path: Path = DEFAULT_INPUT_PATH) -> None:
    """Read puzzle input from disk and print both part solutions.

    Args:
        input_path: Path to the puzzle input file.
    """
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
