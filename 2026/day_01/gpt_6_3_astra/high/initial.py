from collections import Counter
from heapq import nsmallest
from math import prod
from pathlib import Path


def part_one(text: str) -> int | str:
    """Multiply the three most frequent container IDs."""
    counts = Counter(map(int, text.split()))
    return prod(container_id for container_id, _ in counts.most_common(3))


def part_two(text: str) -> int:
    """Multiply the three least frequent container IDs."""
    counts = Counter(map(int, text.split()))
    return prod(nsmallest(3, counts, key=counts.__getitem__))


if __name__ == "__main__":
    text = (Path(__file__).parents[2] / "input.txt").read_text()
    print(part_one(text))
    print(part_two(text))
