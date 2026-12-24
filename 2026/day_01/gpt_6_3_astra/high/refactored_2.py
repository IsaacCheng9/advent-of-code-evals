from collections import Counter
from heapq import nlargest, nsmallest
from math import prod
from pathlib import Path


def _count_ids(text: str) -> Counter[int]:
    return Counter(map(int, text.split()))


def _most_common_product(counts: Counter[int]) -> int:
    return prod(nlargest(3, counts, key=counts.__getitem__))


def _least_common_product(counts: Counter[int]) -> int:
    return prod(nsmallest(3, counts, key=counts.__getitem__))


def part_one(text: str) -> int:
    """Multiply the three most frequent container IDs."""
    return _most_common_product(_count_ids(text))


def part_two(text: str) -> int:
    """Multiply the three least frequent container IDs."""
    return _least_common_product(_count_ids(text))


if __name__ == "__main__":
    counts = _count_ids((Path(__file__).parents[2] / "input.txt").read_text())
    print(_most_common_product(counts))
    print(_least_common_product(counts))
