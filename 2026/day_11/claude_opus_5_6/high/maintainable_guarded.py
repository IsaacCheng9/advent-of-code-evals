"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from collections import defaultdict
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026
INSTRUCTION_PATTERN = re.compile(
    r"acc = (?:acc \+ (-?\d+)|(-?\d+) - acc)"
    r"(?: if acc ([<>]) (-?\d+))?"
)


class Segment(NamedTuple):
    """Represent accumulator values in [start, stop) with a shared count.

    The count is how many location IDs currently map to each value.
    """

    start: int
    stop: int
    count: int


class Instruction(NamedTuple):
    """Represent `acc = sign * acc + offset` with an optional condition."""

    sign: int
    offset: int
    comparison: str | None
    threshold: int

    def runs_on(self, acc: int) -> bool:
        """Return whether the accumulator satisfies the condition."""
        if self.comparison == "<":
            return acc < self.threshold
        if self.comparison == ">":
            return acc > self.threshold
        return True

    def run(self, acc: int) -> int:
        """Return the accumulator after running this instruction."""
        return self.sign * acc + self.offset if self.runs_on(acc) else acc

    def run_segment(self, segment: Segment) -> Segment:
        """Run on a segment whose values all share the condition's outcome."""
        start, stop, count = segment
        if not self.runs_on(start):
            return segment
        if self.sign == 1:
            return Segment(start + self.offset, stop + self.offset, count)
        # Negation reverses the segment, so its last value becomes the first.
        return Segment(self.offset - stop + 1, self.offset - start + 1, count)


def parse_program(text: str) -> list[Instruction]:
    """Parse one instruction per line.

    Raises:
        ValueError: If a line is not a valid instruction.
    """
    program = []
    for line in text.strip().splitlines():
        match = INSTRUCTION_PATTERN.fullmatch(line.strip())
        if match is None:
            raise ValueError(f"Invalid instruction: {line!r}")
        add, subtract_from, comparison, threshold = match.groups()
        program.append(
            Instruction(
                sign=1 if add else -1,
                offset=int(add or subtract_from),
                comparison=comparison,
                threshold=int(threshold or 0),
            )
        )
    return program


def split_by_condition(
    segments: list[Segment], instruction: Instruction
) -> list[Segment]:
    """Split segments so the condition has one outcome within each segment."""
    if instruction.comparison is None:
        return segments

    # Find the first value above the point where the outcome changes.
    cut = instruction.threshold
    if instruction.comparison == ">":
        cut += 1

    pieces = []
    for segment in segments:
        start, stop, count = segment
        if start < cut < stop:
            pieces.append(Segment(start, cut, count))
            pieces.append(Segment(cut, stop, count))
        else:
            pieces.append(segment)
    return pieces


def merge_segments(segments: list[Segment]) -> list[Segment]:
    """Sum overlapping segments into sorted, disjoint segments."""
    changes: defaultdict[int, int] = defaultdict(int)
    for start, stop, count in segments:
        changes[start] += count
        changes[stop] -= count

    # Ignore cancelled changes so adjacent segments with equal counts join up.
    boundaries = sorted(point for point, change in changes.items() if change)
    merged = []
    count = 0
    for start, stop in pairwise(boundaries):
        count += changes[start]
        if count:
            merged.append(Segment(start, stop, count))
    return merged


def part_one(text: str) -> int:
    """Return the location ID reported for the item number of pi."""
    acc = ITEM_NUMBER
    for instruction in parse_program(text):
        acc = instruction.run(acc)
    return acc


def part_two(text: str) -> int:
    """Return how many location IDs produce the item number of pi.

    Push every possible location ID through the program at once, tracking how
    many of them reach each accumulator value. Each instruction cuts the
    number line at most once, so the segment count stays linear in the program
    length even though the number of matching locations grows exponentially.
    """
    program = parse_program(text)
    # An instruction changes the magnitude of the accumulator by at most
    # abs(offset), so no location beyond this limit can reach the item number.
    limit = ITEM_NUMBER + sum(abs(step.offset) for step in program)
    segments = [Segment(-limit, limit + 1, 1)]
    for instruction in program:
        pieces = split_by_condition(segments, instruction)
        segments = merge_segments([instruction.run_segment(piece) for piece in pieces])
    return sum(
        segment.count
        for segment in segments
        if segment.start <= ITEM_NUMBER < segment.stop
    )


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
