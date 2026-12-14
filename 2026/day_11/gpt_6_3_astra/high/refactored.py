"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

from collections.abc import Iterator
from math import inf
from pathlib import Path

ITEM_NUMBER = 2026
type Changes = dict[int | float, int]


def _instructions(text: str) -> Iterator[tuple[str, int, str, int]]:
    """Yield the operation, operand, comparison and threshold of each line."""
    for line in text.splitlines():
        _, _, left, operator, right, *condition = line.split()
        operand = int(right if operator == "+" else left)
        if condition:
            _, _, comparison, threshold = condition
            yield operator, operand, comparison, int(threshold)
        else:
            yield operator, operand, "", 0


def part_one(text: str) -> int:
    """Run the warehouse program starting with item 2026."""
    acc = ITEM_NUMBER
    for operator, operand, comparison, threshold in _instructions(text):
        if comparison == "<" and acc >= threshold:
            continue
        if comparison == ">" and acc <= threshold:
            continue
        acc = acc + operand if operator == "+" else operand - acc
    return acc


def _split(changes: Changes, cut: int) -> tuple[Changes, Changes]:
    """Separate counts for values below cut from those at or above it."""
    below: Changes = {}
    above: Changes = {}
    for x, delta in changes.items():
        if x < cut:
            below[x] = delta
        elif x > cut:
            above[x] = delta

    # Close the lower range and open the upper one at cut. Including the
    # jumps at infinity, each range's changes must sum to zero.
    below[cut] = -sum(below.values())
    above[cut] = -sum(above.values())
    return below, above


def part_two(text: str) -> int:
    """Count the location IDs that produce item 2026."""
    # Store count(x) - count(x - 1) at each boundary x. Start with one
    # location ID per integer. Each split adds at most two boundaries.
    changes: Changes = {-inf: 1, inf: -1}
    for operator, operand, comparison, threshold in _instructions(text):
        if comparison == "<":
            active, skipped = _split(changes, threshold)
        elif comparison == ">":
            skipped, active = _split(changes, threshold + 1)
        else:
            active, skipped = changes, {}

        if operator == "+":
            changes = {x + operand: delta for x, delta in active.items()}
        else:
            # Reflect the boundary between x - 1 and x, reversing its jump.
            changes = {operand + 1 - x: -delta for x, delta in active.items()}

        for x, delta in skipped.items():
            changes[x] = changes.get(x, 0) + delta

    return sum(delta for x, delta in changes.items() if x <= ITEM_NUMBER)


if __name__ == "__main__":
    program = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(program))
    print(part_two(program))
