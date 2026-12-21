"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from collections import defaultdict
from collections.abc import Iterable
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

PI_ITEM_NUMBER = 2026
INSTRUCTION_PATTERN = re.compile(
    r"acc = (?:acc \+ (?P<addend>-?\d+)|(?P<minuend>-?\d+) - acc)"
    r"(?: if acc (?P<comparison>[<>]) (?P<threshold>-?\d+))?"
)


class Condition(NamedTuple):
    """Represent `if acc < threshold` or `if acc > threshold`."""

    comparison: str
    threshold: int

    def holds(self, acc: int) -> bool:
        """Return whether the accumulator satisfies this condition."""
        if self.comparison == "<":
            return acc < self.threshold
        return acc > self.threshold

    @property
    def cut(self) -> int:
        """Return the value whose outcome differs from the value below it."""
        return self.threshold if self.comparison == "<" else self.threshold + 1


class Instruction(NamedTuple):
    """Represent `acc = sign * acc + offset` with an optional condition."""

    sign: int
    offset: int
    condition: Condition | None

    def run(self, acc: int) -> int:
        """Return the accumulator after running this instruction."""
        if self.condition is None or self.condition.holds(acc):
            return self.sign * acc + self.offset
        return acc


class Segment(NamedTuple):
    """Represent accumulator values in [start, stop) with equal origin counts.

    The count is how many location IDs currently map to each value.
    """

    start: int
    stop: int
    count: int


def parse_instruction(line: str) -> Instruction:
    """Parse one line of the program.

    Raises:
        ValueError: If the line is not a valid instruction.
    """
    match = INSTRUCTION_PATTERN.fullmatch(line)
    if match is None:
        raise ValueError(f"Invalid instruction: {line!r}")

    condition = None
    if match["comparison"]:
        condition = Condition(match["comparison"], int(match["threshold"]))
    if match["addend"]:
        return Instruction(1, int(match["addend"]), condition)
    return Instruction(-1, int(match["minuend"]), condition)


def parse_program(text: str) -> list[Instruction]:
    """Parse one instruction per line."""
    return [parse_instruction(line) for line in text.strip().splitlines()]


def split_segment(segment: Segment, cut: int) -> list[Segment]:
    """Split a segment in two at the cut if it falls inside the segment."""
    start, stop, count = segment
    if start < cut < stop:
        return [Segment(start, cut, count), Segment(cut, stop, count)]
    return [segment]


def run_on_segment(instruction: Instruction, segment: Segment) -> list[Segment]:
    """Run an instruction on every value in a segment."""
    pieces = [segment]
    if instruction.condition is not None:
        pieces = split_segment(segment, instruction.condition.cut)

    # The condition has a single outcome within each piece, so running the
    # instruction on the end values is enough to move the whole piece.
    results = []
    for start, stop, count in pieces:
        first, last = sorted((instruction.run(start), instruction.run(stop - 1)))
        results.append(Segment(first, last + 1, count))
    return results


def merge_segments(segments: Iterable[Segment]) -> list[Segment]:
    """Sum overlapping segments into sorted, disjoint segments."""
    count_changes: defaultdict[int, int] = defaultdict(int)
    for start, stop, count in segments:
        count_changes[start] += count
        count_changes[stop] -= count

    # Skip boundaries where the changes cancel out, which joins neighbouring
    # segments that have equal counts.
    boundaries = sorted(value for value, change in count_changes.items() if change)
    merged = []
    count = 0
    for start, stop in pairwise(boundaries):
        count += count_changes[start]
        if count:
            merged.append(Segment(start, stop, count))
    return merged


def count_origins(program: list[Instruction], target: int) -> int:
    """Return how many starting values the program maps to the target.

    Push every possible starting value through the program at once, tracking
    how many of them reach each accumulator value. Merging after each
    instruction keeps the segment count linear in the program length, whereas
    tracing the target backwards could double the candidates at every step.
    """
    # Each instruction reduces the accumulator's magnitude by at most
    # abs(offset), so no starting value beyond this limit can reach the target.
    limit = abs(target) + sum(abs(instruction.offset) for instruction in program)
    segments = [Segment(-limit, limit + 1, 1)]
    for instruction in program:
        segments = merge_segments(
            result
            for segment in segments
            for result in run_on_segment(instruction, segment)
        )
    return sum(count for start, stop, count in segments if start <= target < stop)


def part_one(text: str) -> int:
    """Return the location ID reported for the item number of pi."""
    acc = PI_ITEM_NUMBER
    for instruction in parse_program(text):
        acc = instruction.run(acc)
    return acc


def part_two(text: str) -> int:
    """Return how many location IDs produce the item number of pi."""
    return count_origins(parse_program(text), PI_ITEM_NUMBER)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
