from collections import Counter
from functools import lru_cache
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path


@lru_cache(maxsize=1)
def _count_ids(text: str) -> Counter[int]:
    """Reuse the most recent input's counts across both parts."""
    return Counter(map(int, text.split()))


def part_one(text: str) -> int | str:
    """Multiply the three most common container IDs.

    Args:
        text: Whitespace-separated container IDs.

    Returns:
        The product of the three most frequent IDs.
    """
    counts = _count_ids(text)
    return prod(nlargest(3, counts, key=counts.__getitem__))


def part_two(text: str) -> int | str:
    """Multiply the three least common container IDs.

    Args:
        text: Whitespace-separated container IDs.

    Returns:
        The product of the three least frequent IDs.
    """
    counts = _count_ids(text)
    return prod(nsmallest(3, counts, key=counts.__getitem__))


if __name__ == "__main__":
    text = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
