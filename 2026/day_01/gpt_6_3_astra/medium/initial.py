from collections import Counter
from math import prod


def part_one(text: str) -> int | str:
    """Multiply the three most frequent container IDs."""
    counts = Counter(map(int, text.split()))
    return prod(container_id for container_id, _ in counts.most_common(3))


def part_two(text: str) -> int | str:
    """Multiply the three least frequent container IDs."""
    counts = Counter(map(int, text.split()))
    return prod(container_id for container_id, _ in counts.most_common()[-3:])
