"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse.

Part one runs the program forwards. Part two runs it backwards, tracking the
set of accumulator values that can still produce the wanted item number as
disjoint intervals, because the location IDs are far too many to enumerate.
"""

import re
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026
INSTRUCTION_PATTERN = re.compile(
    r"acc = (?:acc \+ (?P<addend>-?\d+)|(?P<minuend>-?\d+) - acc)"
    r"(?: if acc (?P<comparison>[<>]) (?P<limit>-?\d+))?"
)


class Interval(NamedTuple):
    """Represent an inclusive integer range, empty if low exceeds high."""

    low: int
    high: int

    @property
    def size(self) -> int:
        """Return the number of integers in the interval."""
        return max(0, self.high - self.low + 1)


class Condition(NamedTuple):
    """Represent `acc < limit` or `acc > limit`."""

    comparison: str
    limit: int

    def holds(self, acc: int) -> bool:
        """Return whether the accumulator satisfies the condition."""
        if self.comparison == "<":
            return acc < self.limit
        return acc > self.limit

    def keep_passing(self, interval: Interval) -> Interval:
        """Clip an interval to the values that satisfy the condition."""
        low, high = interval
        if self.comparison == "<":
            return Interval(low, min(high, self.limit - 1))
        return Interval(max(low, self.limit + 1), high)

    def keep_failing(self, interval: Interval) -> Interval:
        """Clip an interval to the values that fail the condition."""
        low, high = interval
        if self.comparison == "<":
            return Interval(max(low, self.limit), high)
        return Interval(low, min(high, self.limit))


class Instruction(NamedTuple):
    """Represent `acc = sign * acc + offset` with an optional condition."""

    sign: int
    offset: int
    condition: Condition | None

    def execute(self, acc: int) -> int:
        """Return the accumulator after running the instruction."""
        if self.condition is None or self.condition.holds(acc):
            return self.sign * acc + self.offset
        return acc

    def find_inputs(self, outputs: Interval) -> list[Interval]:
        """Return the non-empty input intervals that produce the outputs."""
        # The sign is its own inverse, so x = sign * (y - offset). A negative
        # sign reverses the interval, so sort its ends back into order.
        low, high = sorted(self.sign * (y - self.offset) for y in outputs)
        updated = Interval(low, high)
        if self.condition is None:
            return [updated]

        # Either the condition held and the update ran, or it failed and the
        # accumulator was already in the output interval.
        candidates = (
            self.condition.keep_passing(updated),
            self.condition.keep_failing(outputs),
        )
        return [interval for interval in candidates if interval.size > 0]


def parse_instruction(line: str) -> Instruction:
    """Parse one line, raising ValueError if it is not an instruction."""
    match = INSTRUCTION_PATTERN.fullmatch(line)
    if match is None:
        raise ValueError(f"Unknown instruction: {line!r}")

    condition = None
    if match["comparison"] is not None:
        condition = Condition(match["comparison"], int(match["limit"]))
    if match["addend"] is not None:
        return Instruction(1, int(match["addend"]), condition)
    return Instruction(-1, int(match["minuend"]), condition)


def parse_program(raw_input: str) -> list[Instruction]:
    """Parse the program's instructions in execution order."""
    return [parse_instruction(line) for line in raw_input.strip().splitlines()]


def merge_intervals(intervals: list[Interval]) -> list[Interval]:
    """Merge overlapping or adjacent intervals into sorted, disjoint ones."""
    merged: list[Interval] = []
    for interval in sorted(intervals):
        if merged and interval.low <= merged[-1].high + 1:
            previous = merged.pop()
            interval = Interval(previous.low, max(previous.high, interval.high))
        merged.append(interval)
    return merged


def part_one(raw_input: str) -> int:
    """Return the program's output for item number 2026."""
    acc = ITEM_NUMBER
    for instruction in parse_program(raw_input):
        acc = instruction.execute(acc)
    return acc


def part_two(raw_input: str) -> int:
    """Count the location IDs that produce item number 2026."""
    intervals = [Interval(ITEM_NUMBER, ITEM_NUMBER)]
    for instruction in reversed(parse_program(raw_input)):
        # Merge at every step so that no value is counted twice and the number
        # of intervals stays small.
        intervals = merge_intervals(
            [
                source
                for interval in intervals
                for source in instruction.find_inputs(interval)
            ]
        )
    return sum(interval.size for interval in intervals)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
