"""Advent of Code 2026 Day 1: Dusty Shed."""

import sys
from collections import Counter
from math import prod

# Number of IDs to pick from each end of the frequency ranking.
PICK = 3


def parse_ids(text: str) -> list[int]:
    """Parse the puzzle input into a list of container IDs.

    Args:
        text: Puzzle input with one integer ID per line.

    Returns:
        The IDs in input order.
    """
    return [int(token) for token in text.split()]


def multiply_ids_by_frequency(text: str, *, most_common: bool) -> int:
    """Multiply the IDs at one end of the frequency ranking.

    Rank distinct IDs by how often they occur and take the first `PICK` of
    them, either from the most common end or the least common end. The
    selection is only well defined if the last picked ID's count differs from
    the next ID's count, so a tie across that boundary is rejected.

    Args:
        text: Puzzle input with one integer ID per line.
        most_common: Pick the most frequent IDs if true, else the least
            frequent.

    Returns:
        The product of the selected IDs.

    Raises:
        ValueError: If there are fewer than `PICK` distinct IDs, or if a tie
            in counts makes the selection ambiguous.
    """
    counts = Counter(parse_ids(text))
    ranked = sorted(counts.items(), key=lambda item: item[1], reverse=most_common)
    if len(ranked) < PICK:
        raise ValueError(f"Need at least {PICK} distinct IDs, got {len(ranked)}")

    chosen, rest = ranked[:PICK], ranked[PICK:]
    if rest and chosen[-1][1] == rest[0][1]:
        raise ValueError(f"Ambiguous selection at boundary: {ranked[: PICK + 1]}")
    return prod(id_ for id_, _ in chosen)


def part_one(text: str) -> int:
    """Multiply together the three most common IDs."""
    return multiply_ids_by_frequency(text, most_common=True)


def part_two(text: str) -> int:
    """Multiply together the three least common IDs."""
    return multiply_ids_by_frequency(text, most_common=False)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as f:
        data = f.read()
    print(f"Part 1: {part_one(data)}")
    print(f"Part 2: {part_two(data)}")
