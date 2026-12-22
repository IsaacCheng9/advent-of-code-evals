"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026
INSTRUCTION = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<op>[<>]) (?P<limit>-?\d+))?"
)


class Instruction(NamedTuple):
    """Represent `acc = sign * acc + offset` with an optional condition."""

    sign: int
    offset: int
    op: str | None
    limit: int


def parse(raw_input: str) -> list[Instruction]:
    """Parse the program, raising ValueError on an unknown instruction."""
    program = []
    for line in raw_input.strip().splitlines():
        match = INSTRUCTION.fullmatch(line.strip())
        if match is None:
            raise ValueError(f"Unknown instruction: {line!r}")
        is_add = match["add"] is not None
        program.append(
            Instruction(
                sign=1 if is_add else -1,
                offset=int(match["add"] if is_add else match["sub"]),
                op=match["op"],
                limit=int(match["limit"] or 0),
            )
        )
    return program


def run(program: list[Instruction], acc: int) -> int:
    """Run the program on an initial accumulator and return the result."""
    for sign, offset, op, limit in program:
        if op is None or (op == "<" and acc < limit) or (op == ">" and acc > limit):
            acc = sign * acc + offset
    return acc


def part_one(raw_input: str) -> int | str:
    """Return the location ID for item number 2026."""
    return run(parse(raw_input), ITEM_NUMBER)


def merge(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping or adjacent inclusive integer intervals."""
    merged: list[tuple[int, int]] = []
    for low, high in sorted(intervals):
        if merged and low <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], high))
        else:
            merged.append((low, high))
    return merged


def preimage(
    instruction: Instruction, targets: list[tuple[int, int]]
) -> list[tuple[int, int]]:
    """Return every accumulator value that the instruction maps to targets.

    Args:
        instruction: Instruction to invert.
        targets: Inclusive intervals of accepted output values.

    Returns:
        Sorted, disjoint inclusive intervals of input values.
    """
    sign, offset, op, limit = instruction
    sources = []
    for low, high in targets:
        # Invert y = sign * x + offset, which flips the interval if negative.
        first, last = sorted((sign * (low - offset), sign * (high - offset)))
        # Clip the executed branch to inputs that satisfy the condition, and
        # the skipped branch to inputs that fail it.
        if op is None:
            sources.append((first, last))
        elif op == "<":
            sources.append((first, min(last, limit - 1)))
            sources.append((max(low, limit), high))
        else:
            sources.append((max(first, limit + 1), last))
            sources.append((low, min(high, limit)))
    return merge([(low, high) for low, high in sources if low <= high])


def part_two(raw_input: str) -> int | str | None:
    """Count the location IDs that produce item number 2026."""
    intervals = [(ITEM_NUMBER, ITEM_NUMBER)]
    for instruction in reversed(parse(raw_input)):
        intervals = preimage(instruction, intervals)
    return sum(high - low + 1 for low, high in intervals)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
