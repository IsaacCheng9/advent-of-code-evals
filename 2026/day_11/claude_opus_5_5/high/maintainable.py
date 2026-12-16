"""Advent of Code 2026 Day 11: Sprawling Warehouse.

The program is a sequence of single-register instructions, each optionally
guarded by a comparison against the accumulator. Part one runs it forwards.
Part two inverts it: every instruction is the identity where its guard fails
and a slope +/-1 affine map where it holds, so the preimage of an integer
interval is at most a few intervals. Walking the program backwards from the
target value therefore keeps the solution set as a short list of intervals.
"""

import math
import re
import sys
from dataclasses import dataclass

ITEM_NUMBER = 2026

INSTRUCTION_RE = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<op>[<>]) (?P<threshold>-?\d+))?"
)

# A closed integer interval [low, high]; bounds may be +/-math.inf.
type Interval = tuple[int | float, int | float]

EVERYTHING: Interval = (-math.inf, math.inf)


def intersect(a: Interval, b: Interval) -> Interval | None:
    """Return the overlap of two closed intervals, or None if disjoint."""
    low, high = max(a[0], b[0]), min(a[1], b[1])
    return (low, high) if low <= high else None


def merge(intervals: list[Interval]) -> list[Interval]:
    """Sort intervals and coalesce any that overlap or touch."""
    merged: list[Interval] = []
    for low, high in sorted(intervals):
        if merged and low <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], high))
        else:
            merged.append((low, high))
    return merged


@dataclass(frozen=True)
class Instruction:
    """One line of the program.

    Attributes:
        constant: The X in 'acc = acc + X' or 'acc = X - acc'.
        reflects: True for 'acc = X - acc', False for 'acc = acc + X'.
        guard: Accumulator values for which the instruction runs.
        bypass: Accumulator values for which it is skipped.
    """

    constant: int
    reflects: bool
    guard: Interval
    bypass: tuple[Interval, ...]

    @classmethod
    def parse(cls, line: str) -> Instruction:
        """Parse a line such as 'acc = 93 - acc if acc > 10'."""
        parsed = INSTRUCTION_RE.fullmatch(line)
        if parsed is None:
            raise ValueError(f"Unparsed line: {line!r}")

        reflects = parsed["sub"] is not None
        constant = int(parsed["sub"] if reflects else parsed["add"])

        match parsed["op"]:
            case None:
                guard, bypass = EVERYTHING, ()
            case "<":
                threshold = int(parsed["threshold"])
                guard = (-math.inf, threshold - 1)
                bypass = ((threshold, math.inf),)
            case ">":
                threshold = int(parsed["threshold"])
                guard = (threshold + 1, math.inf)
                bypass = ((-math.inf, threshold),)

        return cls(constant, reflects, guard, bypass)

    def apply(self, acc: int) -> int:
        """Return the accumulator after executing this instruction."""
        if intersect((acc, acc), self.guard) is None:
            return acc
        return self.constant - acc if self.reflects else acc + self.constant

    def preimage(self, target: Interval) -> list[Interval]:
        """Return the accumulator values this instruction maps into target.

        Values that run the instruction come from inverting the affine map
        and clipping to the guard; values that skip it pass through
        unchanged, so they are target clipped to the bypass region.
        """
        low, high = target
        if self.reflects:
            inverted = (self.constant - high, self.constant - low)
        else:
            inverted = (low - self.constant, high - self.constant)

        candidates = [intersect(inverted, self.guard)]
        candidates += [intersect(target, region) for region in self.bypass]
        return [interval for interval in candidates if interval is not None]


def parse(text: str) -> list[Instruction]:
    """Parse the program, ignoring blank lines."""
    return [
        Instruction.parse(line.strip()) for line in text.splitlines() if line.strip()
    ]


def part_one(text: str) -> int:
    """Run the program on the item number and return the location ID."""
    acc = ITEM_NUMBER
    for instruction in parse(text):
        acc = instruction.apply(acc)
    return acc


def part_two(text: str) -> int:
    """Count the location IDs that the program maps to the item number.

    Raises:
        ValueError: If infinitely many location IDs reach the item number.
    """
    solutions: list[Interval] = [(ITEM_NUMBER, ITEM_NUMBER)]
    for instruction in reversed(parse(text)):
        solutions = merge(
            [source for target in solutions for source in instruction.preimage(target)]
        )

    count = sum(high - low + 1 for low, high in solutions)
    if math.isinf(count):
        raise ValueError("Infinitely many location IDs produce the item")
    return int(count)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "input.txt"
    with open(path) as file:
        data = file.read()
    print(part_one(data))
    print(part_two(data))
