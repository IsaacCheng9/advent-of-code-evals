from collections import Counter
from heapq import nlargest, nsmallest
from math import prod


def part_one(text: str) -> int:
    """Multiply the three most frequent container IDs."""
    counts = Counter(map(int, text.split()))
    return prod(nlargest(3, counts, key=counts.get))


def part_two(text: str) -> int:
    """Multiply the three least frequent container IDs."""
    counts = Counter(map(int, text.split()))
    return prod(nsmallest(3, counts, key=counts.get))
