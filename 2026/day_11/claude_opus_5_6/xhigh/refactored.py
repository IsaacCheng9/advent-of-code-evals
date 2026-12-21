"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

from collections import defaultdict
from math import inf
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026


class Instruction(NamedTuple):
    """Represent `acc = sign * acc + offset` for `start <= acc < stop`.

    An unconditional instruction applies to the infinite range, and a condition
    makes exactly one end of the range finite.
    """

    sign: int
    offset: int
    start: float
    stop: float


def parse_instruction(line: str) -> Instruction:
    """Parse one line of the logistics software.

    Raises:
        ValueError: If the line is not a recognised instruction.
    """
    operation, _, condition = line.partition(" if ")
    match operation.split():
        case ["acc", "=", "acc", "+", value]:
            sign, offset = 1, int(value)
        case ["acc", "=", value, "-", "acc"]:
            sign, offset = -1, int(value)
        case _:
            raise ValueError(f"Unrecognised operation: {line!r}")
    match condition.split():
        case []:
            start, stop = -inf, inf
        case ["acc", "<", threshold]:
            start, stop = -inf, int(threshold)
        case ["acc", ">", threshold]:
            start, stop = int(threshold) + 1, inf
        case _:
            raise ValueError(f"Unrecognised condition: {line!r}")
    return Instruction(sign, offset, start, stop)


def parse_program(text: str) -> list[Instruction]:
    """Parse the logistics software into a list of instructions."""
    return [parse_instruction(line) for line in text.strip().splitlines()]


def run_program(program: list[Instruction], acc: int) -> int:
    """Return the final accumulator value for a starting value."""
    for sign, offset, start, stop in program:
        if start <= acc < stop:
            acc = sign * acc + offset
    return acc


def move_steps(steps: defaultdict[int, int], instruction: Instruction) -> None:
    """Run an instruction in place on a step function.

    Args:
        steps: The change in height at each position where the height changes.
            The changes sum to zero, as the height is zero at both extremes.
        instruction: The instruction to run on every accumulator value.
    """
    sign, offset, start, stop = instruction
    positions = [position for position in steps if start <= position < stop]
    changes = [steps.pop(position) for position in positions]

    # A non-zero sum means that the condition cuts through a non-zero height.
    # Balance the moving side at the cut, and the remaining side to match.
    if excess := sum(changes):
        cut = int(stop if start == -inf else start)
        positions.append(cut)
        changes.append(-excess)
        steps[cut] += excess

    # Negating mirrors the function, so a rise at a position becomes a fall
    # just after the position's image.
    shift = offset if sign == 1 else offset + 1
    for position, change in zip(positions, changes):
        steps[sign * position + shift] += sign * change


def count_sources(program: list[Instruction], target: int) -> int:
    """Count the starting values for which the program ends on a target.

    Run the program on every starting value at once by tracking how many of
    them hold each accumulator value. This is a step function, and each
    instruction adds at most two steps to it, so the work is O(n^2) in the
    program length however many starting values there are.
    """
    # An instruction changes the accumulator's magnitude by at most its
    # offset's magnitude, so no start beyond this limit can reach the target.
    limit = abs(target) + sum(abs(instruction.offset) for instruction in program)
    steps = defaultdict(int, {-limit: 1, limit + 1: -1})
    for instruction in program:
        move_steps(steps, instruction)
    return sum(change for position, change in steps.items() if position <= target)


def part_one(text: str) -> int:
    """Return the location ID the software reports for the item number."""
    return run_program(parse_program(text), ITEM_NUMBER)


def part_two(text: str) -> int:
    """Return how many location IDs produce the item number."""
    return count_sources(parse_program(text), ITEM_NUMBER)


def main() -> None:
    """Print the answers for the puzzle input."""
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
