"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026
INSTRUCTION = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<subtract_from>-?\d+) - acc)"
    r"(?: if acc (?P<comparison>[<>]) (?P<threshold>-?\d+))?"
)


class Instruction(NamedTuple):
    """Represent an optional test followed by acc = sign * acc + offset."""

    sign: int
    offset: int
    comparison: str | None
    threshold: int


def _parse(text: str) -> list[Instruction]:
    """Parse the program and reject malformed instructions."""
    program = []
    for line in text.strip().splitlines():
        match = INSTRUCTION.fullmatch(line.strip())
        if match is None:
            raise ValueError(f"Invalid instruction: {line!r}")
        program.append(
            Instruction(
                sign=1 if match["add"] is not None else -1,
                offset=int(match["add"] or match["subtract_from"]),
                comparison=match["comparison"],
                threshold=int(match["threshold"] or 0),
            )
        )
    return program


def part_one(text: str) -> int:
    """Run the program with the item number of pi as the accumulator."""
    acc = ITEM_NUMBER
    for sign, offset, comparison, threshold in _parse(text):
        if comparison == "<" and acc >= threshold:
            continue
        if comparison == ">" and acc <= threshold:
            continue
        acc = sign * acc + offset
    return acc


# Store the change in the number of origins between x - 1 and x at key x.
type Changes = dict[int, int]


def _split(changes: Changes, cut: int) -> tuple[Changes, Changes]:
    """Separate counts for values below cut from those at or above cut."""
    left = defaultdict(int)
    right = defaultdict(int)
    for point, delta in changes.items():
        if point < cut:
            left[point] = delta
        else:
            right[point] = delta

    # End the left half at cut and restore its count on the right.
    count = sum(left.values())
    left[cut] = -count
    right[cut] += count
    return left, right


def _apply(changes: Changes, step: Instruction) -> Changes:
    """Move the affected boundaries and add counts where ranges overlap."""
    if step.comparison == "<":
        moving, fixed = _split(changes, step.threshold)
    elif step.comparison == ">":
        fixed, moving = _split(changes, step.threshold + 1)
    else:
        moving, fixed = changes, defaultdict(int)

    if step.sign == 1:
        for point, delta in moving.items():
            fixed[point + step.offset] += delta
    else:
        # Reflection swaps the values on either side of each boundary.
        # The old point - 1 becomes the first value on the new right.
        for point, delta in moving.items():
            fixed[step.offset - point + 1] -= delta

    return {point: delta for point, delta in fixed.items() if delta}


def part_two(text: str) -> int:
    """Count all starting locations that reach the item number of pi.

    Start with one origin per integer in the feasible range. Each condition
    introduces at most two new boundaries, so n instructions take O(n^2)
    time and O(n) space regardless of the number of matching locations.
    """
    program = _parse(text)
    # Each step can reduce the accumulator's magnitude by at most abs(offset).
    limit = abs(ITEM_NUMBER) + sum(abs(step.offset) for step in program)
    changes = {-limit: 1, limit + 1: -1}
    for step in program:
        changes = _apply(changes, step)
    return sum(delta for point, delta in changes.items() if point <= ITEM_NUMBER)


if __name__ == "__main__":
    puzzle_input = Path(__file__).with_name("input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
