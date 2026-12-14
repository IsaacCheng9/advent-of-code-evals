"""Solve Advent of Code 2026 Day 11."""

from collections import Counter
from collections.abc import Iterator
from math import inf
from pathlib import Path

type Interval = tuple[int | float, int | float]


def _instructions(text: str) -> Iterator[tuple[str, int, str, int]]:
    """Yield each operation, operand, comparison and threshold in order."""
    for line in text.splitlines():
        _, _, left, operator, right, *condition = line.split()
        operand = int(right if operator == "+" else left)
        if condition:
            _, _, comparison, threshold = condition
            yield operator, operand, comparison, int(threshold)
        else:
            yield operator, operand, "", 0


def part_one(text: str) -> int:
    """Run the warehouse program with the accumulator set to 2026."""
    acc = 2026
    for operator, operand, comparison, threshold in _instructions(text):
        if comparison == "<" and acc >= threshold:
            continue
        if comparison == ">" and acc <= threshold:
            continue
        acc = acc + operand if operator == "+" else operand - acc
    return acc


def part_two(text: str) -> int:
    """Count the location IDs that produce item 2026."""
    # Each copy of an inclusive interval contributes one ID per integer.
    ranges: Counter[Interval] = Counter({(-inf, inf): 1})
    for operator, operand, comparison, threshold in _instructions(text):
        updated: Counter[Interval] = Counter()
        for (low, high), copies in ranges.items():
            # Carry the part that skips the instruction through unchanged.
            if comparison == "<" and high >= threshold:
                updated[max(low, threshold), high] += copies
                high = threshold - 1
            elif comparison == ">" and low <= threshold:
                updated[low, min(high, threshold)] += copies
                low = threshold + 1

            if low > high:
                continue
            if operator == "+":
                updated[low + operand, high + operand] += copies
            else:
                updated[operand - high, operand - low] += copies
        ranges = updated

    return sum(copies for (low, high), copies in ranges.items() if low <= 2026 <= high)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    program = input_path.read_text()
    print(part_one(program))
    print(part_two(program))
