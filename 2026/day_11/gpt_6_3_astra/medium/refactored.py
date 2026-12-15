import sys
from collections import defaultdict
from collections.abc import Iterator
from math import inf

ITEM = 2026
type Interval = tuple[int | float, int | float]


def _instructions(text: str) -> Iterator[tuple[int, int, str, int]]:
    """Yield each update as sign * acc + offset and its optional guard."""
    for line in text.splitlines():
        if not (tokens := line.split()):
            continue
        _, _, left, operator, right, *guard = tokens
        sign, offset = (1, int(right)) if operator == "+" else (-1, int(left))
        comparison, limit = (guard[2], int(guard[3])) if guard else ("", 0)
        yield sign, offset, comparison, limit


def part_one(text: str) -> int:
    """Run the program with item 2026 in the accumulator."""
    acc = ITEM
    for sign, offset, comparison, limit in _instructions(text):
        if comparison == "<" and acc >= limit:
            continue
        if comparison == ">" and acc <= limit:
            continue
        acc = sign * acc + offset
    return acc


def part_two(text: str) -> int:
    """Count all integer starting values that produce item 2026."""
    # Each inclusive interval contributes its weight to every value in it.
    # Start with one location per integer, including negative locations.
    weights: dict[Interval, int] = {(-inf, inf): 1}
    for sign, offset, comparison, limit in _instructions(text):
        updated: defaultdict[Interval, int] = defaultdict(int)
        for (low, high), weight in weights.items():
            # Carry the skipped portion forward and transform the rest.
            if comparison == "<" and high >= limit:
                updated[max(low, limit), high] += weight
                high = limit - 1
            elif comparison == ">" and low <= limit:
                updated[low, min(high, limit)] += weight
                low = limit + 1

            if low > high:
                continue
            if sign == -1:
                low, high = -high, -low
            updated[low + offset, high + offset] += weight
        weights = updated

    return sum(weight for (low, high), weight in weights.items() if low <= ITEM <= high)


if __name__ == "__main__":
    text = sys.stdin.read()
    print(part_one(text))
    print(part_two(text))
