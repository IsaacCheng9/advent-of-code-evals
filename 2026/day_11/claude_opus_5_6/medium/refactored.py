"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026
INSTRUCTION = re.compile(
    r"acc = (?:acc \+ (?P<addend>-?\d+)|(?P<minuend>-?\d+) - acc)"
    r"(?: if acc (?P<comparison>[<>]) (?P<limit>-?\d+))?"
)

type Interval = tuple[int, int]


class Instruction(NamedTuple):
    """Represent `acc = sign * acc + offset` with an optional condition."""

    sign: int
    offset: int
    comparison: str | None
    limit: int


def parse_program(raw_input: str) -> list[Instruction]:
    """Parse the program, raising ValueError on an unknown instruction."""
    program = []
    for line in raw_input.strip().splitlines():
        match = INSTRUCTION.fullmatch(line)
        if match is None:
            raise ValueError(f"Unknown instruction: {line!r}")
        addend, minuend, comparison, limit = match.groups()
        sign, offset = (1, addend) if addend else (-1, minuend)
        program.append(Instruction(sign, int(offset), comparison, int(limit or 0)))
    return program


def coalesce(intervals: list[Interval]) -> list[Interval]:
    """Join adjacent intervals in a sorted, disjoint list."""
    joined: list[Interval] = []
    for low, high in intervals:
        if joined and joined[-1][1] + 1 == low:
            joined[-1] = (joined[-1][0], high)
        else:
            joined.append((low, high))
    return joined


def find_inputs(instruction: Instruction, outputs: list[Interval]) -> list[Interval]:
    """Return every accumulator value that the instruction maps to outputs.

    Args:
        instruction: Instruction to invert.
        outputs: Sorted, disjoint inclusive intervals of accepted outputs.

    Returns:
        Sorted, disjoint inclusive intervals of inputs.
    """
    sign, offset, comparison, limit = instruction
    # Invert the arithmetic. Negation reverses the number line, so swap each
    # interval's bounds and walk the list backwards to keep it sorted.
    if sign == 1:
        executed = [(low - offset, high - offset) for low, high in outputs]
    else:
        executed = [(offset - high, offset - low) for low, high in reversed(outputs)]
    if comparison is None:
        return executed

    # Split the number line where the condition flips. Inputs on one side run
    # the instruction, and inputs on the other side pass through unchanged.
    if comparison == "<":
        split, below, above = limit, executed, outputs
    else:
        split, below, above = limit + 1, outputs, executed
    inputs = [(low, min(high, split - 1)) for low, high in below if low < split]
    inputs += [(max(low, split), high) for low, high in above if high >= split]
    # Coalesce the pieces, as repeated splitting otherwise grows the list
    # exponentially.
    return coalesce(inputs)


def part_one(raw_input: str) -> int:
    """Return the location ID that the program reports for item 2026."""
    acc = ITEM_NUMBER
    for sign, offset, comparison, limit in parse_program(raw_input):
        if (
            comparison is None
            or (comparison == "<" and acc < limit)
            or (comparison == ">" and acc > limit)
        ):
            acc = sign * acc + offset
    return acc


def part_two(raw_input: str) -> int:
    """Count the location IDs that produce item number 2026."""
    # Work backwards from the item number to every input that reaches it.
    intervals = [(ITEM_NUMBER, ITEM_NUMBER)]
    for instruction in reversed(parse_program(raw_input)):
        intervals = find_inputs(instruction, intervals)
    return sum(high - low + 1 for low, high in intervals)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
