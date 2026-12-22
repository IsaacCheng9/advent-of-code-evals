"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

from collections import Counter
from math import inf
from pathlib import Path
from typing import NamedTuple

PI_ITEM_NUMBER = 2026

# Map each position where a step function changes to the change in its height
# there. Only the infinite ends are floats, so finite positions stay exact.
type StepFunction = Counter[float]


class Instruction(NamedTuple):
    """Store an instruction that runs only when `start <= acc < stop`."""

    negate: bool
    offset: int
    start: float
    stop: float

    def run(self, acc: int) -> int:
        """Return the accumulator after this instruction."""
        if not self.start <= acc < self.stop:
            return acc
        return self.offset - acc if self.negate else self.offset + acc


def parse_condition(words: list[str]) -> tuple[float, float]:
    """Return the half-open accumulator range that satisfies a condition."""
    match words:
        case []:
            return -inf, inf
        case ["if", "acc", "<", limit]:
            return -inf, int(limit)
        case ["if", "acc", ">", limit]:
            return int(limit) + 1, inf
        case _:
            raise ValueError(f"Unrecognised condition: {' '.join(words)!r}")


def parse_instruction(line: str) -> Instruction:
    """Parse one line of the logistics software."""
    match line.split():
        case ["acc", "=", "acc", "+", offset, *condition]:
            negate = False
        case ["acc", "=", offset, "-", "acc", *condition]:
            negate = True
        case _:
            raise ValueError(f"Unrecognised instruction: {line!r}")
    start, stop = parse_condition(condition)
    return Instruction(negate, int(offset), start, stop)


def parse_program(text: str) -> list[Instruction]:
    """Parse the logistics software into its instructions."""
    return [parse_instruction(line) for line in text.strip().splitlines()]


def run_program(program: list[Instruction], acc: int) -> int:
    """Return the final accumulator for a given starting value."""
    for instruction in program:
        acc = instruction.run(acc)
    return acc


def height_at(steps: StepFunction, value: float) -> int:
    """Return the height of a step function at a value."""
    return sum(change for position, change in steps.items() if position <= value)


def restrict(steps: StepFunction, start: float, stop: float) -> StepFunction:
    """Return a step function that is zero outside `start <= value < stop`."""
    inside = Counter({p: change for p, change in steps.items() if start < p < stop})
    inside[start] = height_at(steps, start)
    inside[stop] = -inside.total()
    return inside


def run_on_all(instruction: Instruction, ways: StepFunction) -> StepFunction:
    """Run an instruction on every accumulator value at once.

    Args:
        instruction: The instruction to run.
        ways: The number of starting values that reach each accumulator value
            before the instruction.

    Returns:
        The number of starting values that reach each accumulator value after
        the instruction.
    """
    affected = restrict(ways, instruction.start, instruction.stop)
    result = ways.copy()
    result.subtract(affected)

    for position, change in affected.items():
        if instruction.negate:
            # Negation reverses the number line, so a rise on reaching a
            # position becomes a fall just after its image.
            result[instruction.offset - position + 1] -= change
        else:
            result[instruction.offset + position] += change

    # Drop cancelled steps, or their number could double every instruction.
    return Counter({p: change for p, change in result.items() if change})


def count_starting_values(program: list[Instruction], target: int) -> int:
    """Count the starting values for which a program ends on a target.

    Working backwards from the target would branch at each condition and visit
    every starting value separately. Working forwards instead merges starting
    values as soon as they share an accumulator value. Each instruction adds at
    most two steps, so this takes O(n^2) time for n instructions.
    """
    # Any integer can be a starting value, so each one begins with one way.
    ways: StepFunction = Counter({-inf: 1, inf: -1})
    for instruction in program:
        ways = run_on_all(instruction, ways)
    return height_at(ways, target)


def part_one(text: str) -> int:
    """Return the output of the logistics software for the item number."""
    return run_program(parse_program(text), PI_ITEM_NUMBER)


def part_two(text: str) -> int:
    """Return how many location IDs produce the item number."""
    return count_starting_values(parse_program(text), PI_ITEM_NUMBER)


def main() -> None:
    """Print the answers for the puzzle input."""
    text = (Path(__file__).resolve().parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
