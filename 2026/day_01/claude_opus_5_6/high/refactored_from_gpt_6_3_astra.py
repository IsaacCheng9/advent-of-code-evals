from collections import Counter
from heapq import nsmallest
from math import prod
from pathlib import Path


def count_ids(text: str) -> Counter[int]:
    """Count how many containers carry each ID."""
    return Counter(map(int, text.split()))


def part_one(text: str) -> int:
    """Multiply the three most common container IDs."""
    return prod(id_ for id_, _ in count_ids(text).most_common(3))


def part_two(text: str) -> int:
    """Multiply the three least common container IDs."""
    counts = count_ids(text)
    return prod(nsmallest(3, counts, key=counts.__getitem__))


if __name__ == "__main__":
    text = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
