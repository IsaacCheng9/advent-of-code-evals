"""Advent of Code 2026 Day 1: Dusty Shed."""

import sys
from collections import Counter
from math import prod
from pathlib import Path

PICK = 3


def _rank_ids(text: str) -> list[tuple[int, int]]:
    """Return (ID, count) pairs ordered from most to least common."""
    return Counter(map(int, text.split())).most_common()


def _product_of_first_ids(ranked: list[tuple[int, int]]) -> int:
    """Multiply the first PICK IDs of a frequency ranking.

    Only a tie straddling the cut-off can change the answer, since the order
    of the chosen IDs does not affect their product.

    Args:
        ranked: (ID, count) pairs ordered by count.

    Returns:
        The product of the first PICK IDs.

    Raises:
        ValueError: If the last chosen ID ties with the next one, which makes
            the selection ambiguous.
    """
    chosen = ranked[:PICK]
    if len(ranked) > PICK and ranked[PICK - 1][1] == ranked[PICK][1]:
        raise ValueError(f"Ambiguous cut-off after {chosen}: {ranked[PICK]}")
    return prod(id_ for id_, _ in chosen)


def part_one(text: str) -> int:
    """Multiply together the three most frequently occurring IDs."""
    return _product_of_first_ids(_rank_ids(text))


def part_two(text: str) -> int:
    """Multiply together the three least frequently occurring IDs."""
    return _product_of_first_ids(_rank_ids(text)[::-1])


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    data = path.read_text()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
