"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from math import inf
from pathlib import Path

ITEM = 2026
type Bound = int | float
type Interval = tuple[Bound, Bound]


@dataclass(frozen=True)
class Instruction:
    """Represent an operation and the inclusive bounds where it runs."""

    operator: str
    operand: int
    minimum: Bound = -inf
    maximum: Bound = inf

    def transform[T: (int, float)](self, acc: T) -> T:
        """Apply the arithmetic unconditionally to a value or endpoint."""
        return acc + self.operand if self.operator == "+" else self.operand - acc

    def outputs(self, interval: Interval) -> Iterator[Interval]:
        """Yield each piece of the input interval after this instruction."""
        low, high = interval
        if low < self.minimum:
            yield low, min(high, self.minimum - 1)
        if high > self.maximum:
            yield max(low, self.maximum + 1), high

        # Transform only the intersection and restore order after subtraction.
        start = max(low, self.minimum)
        end = min(high, self.maximum)
        if start <= end:
            first = self.transform(start)
            last = self.transform(end)
            yield min(first, last), max(first, last)


def _instructions(text: str) -> Iterator[Instruction]:
    """Convert strict comparisons to inclusive integer bounds."""
    for line in text.splitlines():
        _, _, left, operator, right, *condition = line.split()
        operand = int(right if operator == "+" else left)
        if not condition:
            yield Instruction(operator, operand)
            continue

        _, _, comparison, threshold = condition
        if comparison == "<":
            yield Instruction(operator, operand, maximum=int(threshold) - 1)
        else:
            yield Instruction(operator, operand, minimum=int(threshold) + 1)


def part_one(text: str) -> int:
    """Run the warehouse program starting with the item number."""
    acc = ITEM
    for instruction in _instructions(text):
        if instruction.minimum <= acc <= instruction.maximum:
            acc = instruction.transform(acc)
    return acc


def part_two(text: str) -> int:
    """Count the location IDs that produce the item number.

    Each copy of an interval represents one starting ID per accumulator
    value in that interval. Both operations map integers one-to-one within
    each piece, so overlapping outputs contribute independently.
    """
    counts: Counter[Interval] = Counter({(-inf, inf): 1})
    for instruction in _instructions(text):
        updated: Counter[Interval] = Counter()
        for interval, copies in counts.items():
            for output in instruction.outputs(interval):
                updated[output] += copies
        counts = updated

    return sum(copies for (low, high), copies in counts.items() if low <= ITEM <= high)


if __name__ == "__main__":
    program = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(part_one(program))
    print(part_two(program))
