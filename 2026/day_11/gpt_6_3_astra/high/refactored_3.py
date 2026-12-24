"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

from collections.abc import Iterator
from math import inf
from pathlib import Path

ITEM = 2026
type Bound = int | float
type Interval = tuple[Bound, Bound]


def _instructions(text: str) -> Iterator[tuple[str, int, Bound, Bound]]:
    """Yield each operation, operand and inclusive bounds for execution."""
    for line in text.splitlines():
        _, _, left, op, right, *condition = line.split()
        operand = int(right if op == "+" else left)
        lower, upper = -inf, inf
        if condition:
            _, _, comparison, threshold = condition
            if comparison == "<":
                upper = int(threshold) - 1
            else:
                lower = int(threshold) + 1
        yield op, operand, lower, upper


def part_one(text: str) -> int:
    """Run the warehouse program starting at item 2026."""
    acc = ITEM
    for op, operand, lower, upper in _instructions(text):
        if lower <= acc <= upper:
            acc = acc + operand if op == "+" else operand - acc
    return acc


def part_two(text: str) -> int:
    """Count the location IDs that produce item 2026.

    Start with one location per integer. Translation and reflection both
    preserve that uniform count within an interval. Add the counts when
    intervals coincide and sum overlapping intervals at the end.
    """
    ranges: dict[Interval, int] = {(-inf, inf): 1}
    for op, operand, lower, upper in _instructions(text):
        updated: dict[Interval, int] = {}
        for (lo, hi), count in ranges.items():
            # Keep the skipped portion unchanged. Only one bound is finite
            # for a conditional instruction, so at most one end is cut.
            if lo < lower:
                skipped = lo, min(hi, lower - 1)
                updated[skipped] = updated.get(skipped, 0) + count
                lo = lower
            elif hi > upper:
                skipped = max(lo, upper + 1), hi
                updated[skipped] = updated.get(skipped, 0) + count
                hi = upper

            if lo > hi:
                continue
            if op == "+":
                moved = lo + operand, hi + operand
            else:
                moved = operand - hi, operand - lo
            updated[moved] = updated.get(moved, 0) + count
        ranges = updated

    return sum(count for (lo, hi), count in ranges.items() if lo <= ITEM <= hi)


if __name__ == "__main__":
    program = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(program))
    print(part_two(program))
