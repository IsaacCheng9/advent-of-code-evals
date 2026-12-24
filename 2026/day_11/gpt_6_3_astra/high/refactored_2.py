"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

from collections.abc import Iterator
from math import inf
from pathlib import Path

TARGET = 2026
type Changes = list[tuple[int | float, int]]


def _instructions(text: str) -> Iterator[tuple[str, int, str, int]]:
    """Yield the operation, operand, comparison and threshold of each line."""
    for line in text.splitlines():
        _, _, left, op, right, *condition = line.split()
        operand = int(right if op == "+" else left)
        if condition:
            _, _, comparison, threshold = condition
            yield op, operand, comparison, int(threshold)
        else:
            yield op, operand, "", 0


def part_one(text: str) -> int:
    """Run the warehouse program with the accumulator set to 2026."""
    acc = TARGET
    for op, operand, comparison, threshold in _instructions(text):
        if comparison == "<" and acc >= threshold:
            continue
        if comparison == ">" and acc <= threshold:
            continue
        acc = acc + operand if op == "+" else operand - acc
    return acc


def _split(changes: Changes, cut: int) -> tuple[Changes, Changes]:
    """Separate the counts below cut from those at or above it.

    Each (position, delta) changes the count starting at position. Close
    the left half at the cut and reopen the same count on the right.
    """
    below = []
    above = []
    count = 0
    for change in changes:
        position, delta = change
        if position < cut:
            below.append(change)
            count += delta
        else:
            above.append(change)
    if count:
        below.append((cut, -count))
        above.append((cut, count))
    return below, above


def part_two(text: str) -> int:
    """Count all starting locations that produce item 2026.

    Represent each half-open interval [a, b) by a rise at a and a fall at b.
    Initially every integer has one location. Each condition adds at most
    two changes, so the program takes quadratic time and linear space.
    """
    changes: Changes = [(-inf, 1), (inf, -1)]
    for op, operand, comparison, threshold in _instructions(text):
        if comparison == "<":
            active, skipped = _split(changes, threshold)
        elif comparison == ">":
            skipped, active = _split(changes, threshold + 1)
        else:
            active, skipped = changes, []

        if op == "+":
            changes = [(x + operand, delta) for x, delta in active]
        else:
            # Reflect [a, b) to [operand - b + 1, operand - a + 1).
            changes = [(operand + 1 - x, -delta) for x, delta in active]
        changes.extend(skipped)

    return sum(delta for x, delta in changes if x <= TARGET)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    program = input_path.read_text()
    print(part_one(program))
    print(part_two(program))
