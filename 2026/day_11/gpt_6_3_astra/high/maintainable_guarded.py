"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

from collections import defaultdict
from collections.abc import Iterator
from math import inf
from pathlib import Path

ITEM = 2026

type Bound = int | float
type Interval = tuple[Bound, Bound]
type Instruction = tuple[str, int, Bound, Bound]


def _instructions(text: str) -> Iterator[Instruction]:
    """Yield the operator, operand and inclusive bounds for execution."""
    for line in text.splitlines():
        fields = line.split()
        # Parse "acc = acc + X" or "acc = X - acc", optionally followed by
        # "if acc < Y" or "if acc > Y".
        operator = fields[3]
        operand = int(fields[4] if operator == "+" else fields[2])
        if len(fields) == 5:
            yield operator, operand, -inf, inf
        elif fields[7] == "<":
            yield operator, operand, -inf, int(fields[8]) - 1
        else:
            yield operator, operand, int(fields[8]) + 1, inf


def part_one(text: str) -> int:
    """Run the program with the item number as the initial accumulator."""
    acc = ITEM
    for operator, operand, start, end in _instructions(text):
        if start <= acc <= end:
            acc = acc + operand if operator == "+" else operand - acc
    return acc


def part_two(text: str) -> int:
    """Count the starting locations that produce the requested item.

    Each interval contributes its count to every integer it covers. Combine
    identical intervals and sum overlapping contributions at the target.
    """
    counts: dict[Interval, int] = {(-inf, inf): 1}
    for operator, operand, start, end in _instructions(text):
        updated: defaultdict[Interval, int] = defaultdict(int)
        for (low, high), count in counts.items():
            if high < start or low > end:
                updated[low, high] += count
                continue

            # Only one end can fall outside a one-sided condition.
            if low < start:
                updated[low, start - 1] += count
                low = start
            elif high > end:
                updated[end + 1, high] += count
                high = end

            if operator == "+":
                updated[low + operand, high + operand] += count
            else:
                updated[operand - high, operand - low] += count
        counts = updated

    return sum(count for (low, high), count in counts.items() if low <= ITEM <= high)


if __name__ == "__main__":
    program = Path(__file__).with_name("input.txt").read_text()
    print(part_one(program))
    print(part_two(program))
