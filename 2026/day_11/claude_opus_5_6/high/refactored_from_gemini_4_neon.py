"""Advent of Code 2026 Day 11: Sprawling Warehouse.

Part two pushes every integer through the program at once, tracking how many
starting values currently share each accumulator value. That count is piecewise
constant, and each instruction adds at most two breakpoints to it, so it stays
small even though the number of matching inputs is huge.
"""

import re
import sys
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026

INSTRUCTION_RE = re.compile(
    r"acc = (?:acc \+ (?P<addend>-?\d+)|(?P<minuend>-?\d+) - acc)"
    r"(?: if acc (?P<comparison>[<>]) (?P<limit>-?\d+))?"
)


class Instruction(NamedTuple):
    """Represent one instruction, with its condition as a split point.

    Attributes:
        negates: Whether to compute operand - acc rather than acc + operand.
        operand: Constant used by the instruction.
        split: Value separating inputs that run the instruction from those
            that skip it, or None if it always runs.
        runs_below: Whether inputs below split run the instruction, rather
            than inputs at or above it.
    """

    negates: bool
    operand: int
    split: int | None
    runs_below: bool


def parse_instruction(line: str) -> Instruction:
    """Parse one line of the program.

    Raises:
        ValueError: If the line is not a valid instruction.
    """
    match = INSTRUCTION_RE.fullmatch(line)
    if match is None:
        raise ValueError(f"Invalid instruction: {line!r}")
    addend, minuend, comparison, limit = match.groups()

    split = None
    if limit is not None:
        # For integers, acc > limit is the same as acc >= limit + 1.
        split = int(limit) + (comparison == ">")
    return Instruction(
        negates=addend is None,
        operand=int(minuend if addend is None else addend),
        split=split,
        runs_below=comparison == "<",
    )


def parse_program(text: str) -> list[Instruction]:
    """Parse every non-blank line of the program."""
    return [
        parse_instruction(line.strip())
        for line in text.splitlines()
        if line.strip()
    ]


def run_program(program: list[Instruction], acc: int) -> int:
    """Return the accumulator after running the program from acc."""
    for negates, operand, split, runs_below in program:
        if split is None or (acc < split) == runs_below:
            acc = operand - acc if negates else acc + operand
    return acc


class Counts(NamedTuple):
    """Represent how many starting values lead to each accumulator value.

    Attributes:
        leftmost: Count for all sufficiently small accumulator values.
        jumps: Change in count from value - 1 to value, keyed by value.
    """

    leftmost: int
    jumps: dict[int, int]

    def at(self, value: int) -> int:
        """Return the count for one accumulator value."""
        return self.leftmost + sum(
            jump for start, jump in self.jumps.items() if start <= value
        )

    def cut(self, split: int) -> tuple[Counts, Counts]:
        """Separate the counts below split from those at or above it."""
        below = {v: jump for v, jump in self.jumps.items() if v < split}
        above = {v: jump for v, jump in self.jumps.items() if v > split}
        # Drop to zero at the split on one side; rise from zero on the other.
        below[split] = -self.at(split - 1)
        above[split] = self.at(split)
        return Counts(self.leftmost, below), Counts(0, above)

    def move(self, negates: bool, operand: int) -> Counts:
        """Apply the arithmetic of an instruction to every value."""
        if not negates:
            return Counts(
                self.leftmost,
                {v + operand: jump for v, jump in self.jumps.items()},
            )
        # Mirroring swaps the two ends and reverses each jump. A jump between
        # v - 1 and v lands between operand - v and operand - v + 1.
        return Counts(
            self.leftmost + sum(self.jumps.values()),
            {operand - v + 1: -jump for v, jump in self.jumps.items()},
        )

    def merge(self, other: Counts) -> Counts:
        """Add two sets of counts, dropping jumps that cancel out."""
        jumps = self.jumps.copy()
        for v, jump in other.jumps.items():
            jumps[v] = jumps.get(v, 0) + jump
        return Counts(
            self.leftmost + other.leftmost,
            {v: jump for v, jump in jumps.items() if jump},
        )


def count_inputs(program: list[Instruction]) -> Counts:
    """Return how many starting values produce each final value."""
    counts = Counts(leftmost=1, jumps={})
    for negates, operand, split, runs_below in program:
        if split is None:
            counts = counts.move(negates, operand)
            continue
        below, above = counts.cut(split)
        run, skipped = (below, above) if runs_below else (above, below)
        counts = run.move(negates, operand).merge(skipped)
    return counts


def part_one(text: str) -> int:
    """Return the program's output for the item number."""
    return run_program(parse_program(text), ITEM_NUMBER)


def part_two(text: str) -> int:
    """Return how many location IDs produce the item number."""
    return count_inputs(parse_program(text)).at(ITEM_NUMBER)


def main() -> None:
    """Print both answers for the input file given on the command line."""
    default_path = Path(__file__).with_name("input.txt")
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    text = path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
