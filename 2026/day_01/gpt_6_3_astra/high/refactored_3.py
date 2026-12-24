from collections import Counter
from functools import lru_cache
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path


@lru_cache(maxsize=1)
def _counts(text: str) -> Counter[int]:
    """Share the latest frequency table between parts.

    Args:
        text: Whitespace-separated container IDs.

    Returns:
        The count for each ID. Treat the cached counter as read-only.
    """
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Multiply the three most frequent container IDs.

    Args:
        text: Whitespace-separated container IDs.

    Returns:
        The product of the three most frequent IDs.
    """
    counts = _counts(text)
    return prod(nlargest(3, counts, key=counts.__getitem__))


def part_two(text: str) -> int:
    """Multiply the three least frequent container IDs.

    Args:
        text: Whitespace-separated container IDs.

    Returns:
        The product of the three least frequent IDs.
    """
    counts = _counts(text)
    return prod(nsmallest(3, counts, key=counts.__getitem__))


if __name__ == "__main__":
    text = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
