"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from collections import defaultdict
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026
INSTRUCTION_PATTERN = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<subtract_from>-?\d+) - acc)"
    r"(?: if acc (?P<comparison>[<>]) (?P<threshold>-?\d+))?"
)


class Segment(NamedTuple):
    """Represent values in [start, stop) that share an origin count.

    The count is how many starting values currently map to each value.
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

    def run(self, acc: int) -> int:
        """Return the accumulator after running this instruction."""
        if self.comparison == "<" and acc >= self.threshold:
            return acc
        if self.comparison == ">" and acc <= self.threshold:
            return acc
        return self.sign * acc + self.offset


def parse_program(text: str) -> list[Instruction]:
    """Parse one instruction per non-empty line.

    Raises:
        ValueError: If a line is not a valid instruction.
    """
    program = []
    for line in text.strip().splitlines():
        match = INSTRUCTION_PATTERN.fullmatch(line.strip())
        if match is None:
            raise ValueError(f"Invalid instruction: {line!r}")
        is_add = match["add"] is not None
        program.append(
            Instruction(
                sign=1 if is_add else -1,
                offset=int(match["add"] if is_add else match["subtract_from"]),
                comparison=match["comparison"],
                threshold=int(match["threshold"] or 0),
            )
        )
    return program


def part_one(text: str) -> int | str:
    """Return the location ID reported for the item number of pi."""
    acc = ITEM_NUMBER
    for instruction in parse_program(text):
        acc = instruction.run(acc)
    return acc


def apply_to_segment(instruction: Instruction, segment: Segment) -> list[Segment]:
    """Split a segment on the condition and transform the affected part."""
    start, stop, count = segment
    run_start, run_stop = start, stop
    if instruction.comparison == "<":
        run_stop = max(start, min(stop, instruction.threshold))
    elif instruction.comparison == ">":
        run_start = min(stop, max(start, instruction.threshold + 1))

    if instruction.sign == 1:
        new_start = run_start + instruction.offset
    else:
        # Negation reverses the segment, so its last value becomes the first.
        new_start = instruction.offset - (run_stop - 1)
    pieces = [
        Segment(start, run_start, count),
        Segment(new_start, new_start + run_stop - run_start, count),
        Segment(run_stop, stop, count),
    ]
    return [piece for piece in pieces if piece.start < piece.stop]


def merge_segments(segments: list[Segment]) -> list[Segment]:
    """Sum overlapping segments into sorted, disjoint segments."""
    changes: defaultdict[int, int] = defaultdict(int)
    for start, stop, count in segments:
        changes[start] += count
        changes[stop] -= count

    boundaries = sorted(point for point, change in changes.items() if change)
    merged = []
    count = 0
    for start, stop in pairwise(boundaries):
        count += changes[start]
        if count:
            merged.append(Segment(start, stop, count))
    return merged


def part_two(text: str) -> int | str | None:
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
        segments = merge_segments(
            [
                piece
                for segment in segments
                for piece in apply_to_segment(instruction, segment)
            ]
        )
    return sum(
        segment.count
        for segment in segments
        if segment.start <= ITEM_NUMBER < segment.stop
    )


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
