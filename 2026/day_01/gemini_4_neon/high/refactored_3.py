"""Advent of Code 2026 Day 1: Dusty Shed."""

import heapq
import sys
from collections import Counter
from math import prod
from pathlib import Path

_GROUP_SIZE = 3


def _extreme_id_product(text: str, *, most_common: bool) -> int:
    """Multiply the most or least frequent container IDs.

    Counts whitespace-separated integer IDs in a single streaming pass and
    selects the top or bottom _GROUP_SIZE keys via bounded heap selection in
    O(n + u log k) time (n entries, u unique IDs, k = _GROUP_SIZE).

    Args:
        text: Raw puzzle input containing one integer ID per line.
        most_common: Select highest-frequency IDs when True, else lowest.

    Returns:
        Product of the selected container IDs.

    Raises:
        ValueError: If fewer than _GROUP_SIZE distinct IDs are present.
    """
    counts = Counter(map(int, text.split()))
    if len(counts) < _GROUP_SIZE:
        msg = f"Expected at least {_GROUP_SIZE} distinct IDs, got {len(counts)}"
        raise ValueError(msg)
    selector = heapq.nlargest if most_common else heapq.nsmallest
    return prod(selector(_GROUP_SIZE, counts, key=counts.__getitem__))


def part_one(text: str) -> int:
    """Return the product of the three most common container IDs.

    Args:
        text: Raw puzzle input containing one integer ID per line.

    Returns:
        Product of the three most frequently occurring container IDs.
    """
    return _extreme_id_product(text, most_common=True)


def part_two(text: str) -> int:
    """Return the product of the three least common container IDs.

    Args:
        text: Raw puzzle input containing one integer ID per line.

    Returns:
        Product of the three least frequently occurring container IDs.
    """
    return _extreme_id_product(text, most_common=False)


def _find_input_path() -> Path:
    """Locate input.txt in this directory or the nearest ancestor directory."""
    for directory in Path(__file__).resolve().parents:
        candidate = directory / "input.txt"
        if candidate.is_file():
            return candidate
    msg = "Could not locate input.txt in script directory or any parent"
    raise FileNotFoundError(msg)


def main() -> None:
    """Solve both parts using an explicit input path or nearest input.txt."""
    input_path = Path(sys.argv[1]) if len(sys.argv) > 1 else _find_input_path()
    puzzle_input = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")


if __name__ == "__main__":
    main()
