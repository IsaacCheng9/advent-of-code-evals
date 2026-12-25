from collections import Counter
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path


def _count_ids(text: str) -> Counter[int]:
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Multiply the three most frequent container IDs."""
    counts = _count_ids(text)
    most_common = nlargest(3, counts, key=counts.get)
    return prod(most_common)


def part_two(text: str) -> int:
    """Multiply the three least frequent container IDs."""
    counts = _count_ids(text)
    least_common = nsmallest(3, counts, key=counts.get)
    return prod(least_common)


if __name__ == "__main__":
    text = Path(__file__).with_name("input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
