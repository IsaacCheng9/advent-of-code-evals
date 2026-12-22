"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from collections import Counter
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026

INSTRUCTION_PATTERN = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<subtract_from>-?\d+) - acc)"
    r"(?: if acc (?P<comparison>[<>]) (?P<threshold>-?\d+))?"
)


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


def parse_instruction(line: str) -> Instruction:
    """Parse one line of the logistics software.

    Raises:
        ValueError: If the line is not a recognised instruction.
    """
    match = INSTRUCTION_PATTERN.fullmatch(line.strip())
    if match is None:
        raise ValueError(f"Unrecognised instruction: {line!r}")
    is_add = match["add"] is not None
    return Instruction(
        sign=1 if is_add else -1,
        offset=int(match["add"] if is_add else match["subtract_from"]),
        comparison=match["comparison"],
        threshold=int(match["threshold"] or 0),
    )


def parse_program(text: str) -> list[Instruction]:
    """Parse the logistics software into a list of instructions."""
    return [parse_instruction(line) for line in text.strip().splitlines()]


def locate(program: list[Instruction], item: int) -> int:
    """Return the location ID the program reports for an item number."""
    acc = item
    for instruction in program:
        acc = instruction.run(acc)
    return acc


def part_one(text: str) -> int | str:
    """Return the location ID of the official North Pole copy of pi."""
    return locate(parse_program(text), ITEM_NUMBER)


def split_deltas(
    deltas: Counter[int], boundary: int
) -> tuple[Counter[int], Counter[int]]:
    """Split a step function into its parts below and from a boundary.

    The height reached just below the boundary is closed off in the lower part
    and reopened in the upper part, so both parts still sum to zero.
    """
    below = Counter({p: d for p, d in deltas.items() if p < boundary})
    above = Counter({p: d for p, d in deltas.items() if p >= boundary})
    height = below.total()
    below[boundary] -= height
    above[boundary] += height
    return below, above


def push_deltas(instruction: Instruction, deltas: Counter[int]) -> Counter[int]:
    """Return the step function after running an instruction on every value."""
    if instruction.comparison == "<":
        affected, result = split_deltas(deltas, instruction.threshold)
    elif instruction.comparison == ">":
        result, affected = split_deltas(deltas, instruction.threshold + 1)
    else:
        affected, result = deltas, Counter()

    # Negating reverses each step, so a rise at p becomes a fall just after
    # the image of p.
    shift = instruction.offset + (instruction.sign < 0)
    for position, delta in affected.items():
        result[instruction.sign * position + shift] += instruction.sign * delta
    return result


def count_sources(program: list[Instruction], target: int) -> int:
    """Count the starting values for which the program ends on a target.

    Track how many starting values reach each accumulator value. This is a
    step function, stored as the change in height at each position where it
    steps. Starting values that converge on the same accumulator value are
    merged, and each instruction adds at most two steps, so the work is
    O(n^2) in the program length however many starting values there are.
    """
    # Each instruction moves the accumulator's magnitude by at most its
    # offset's magnitude, so no start outside this bound can reach the target.
    bound = abs(target) + sum(abs(step.offset) for step in program)
    deltas = Counter({-bound: 1, bound + 1: -1})
    for instruction in program:
        deltas = push_deltas(instruction, deltas)
    return sum(d for position, d in deltas.items() if position <= target)


def part_two(text: str) -> int | str:
    """Return how many location IDs hold the official copy of pi."""
    return count_sources(parse_program(text), ITEM_NUMBER)


def main() -> None:
    """Print the answers for the puzzle input."""
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
