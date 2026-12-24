"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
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


def parse_program(text: str) -> list[Instruction]:
    """Parse one instruction per line.

    Raises:
        ValueError: If a line is not a valid instruction.
    """
    program = []
    for line in text.strip().splitlines():
        match = INSTRUCTION_PATTERN.fullmatch(line)
        if match is None:
            raise ValueError(f"Invalid instruction: {line!r}")
        add, subtract_from, comparison, threshold = match.groups()
        program.append(
            Instruction(
                sign=-1 if add is None else 1,
                offset=int(add or subtract_from),
                comparison=comparison,
                threshold=int(threshold or 0),
            )
        )
    return program


def split_changes(
    changes: dict[int, int], boundary: int
) -> tuple[dict[int, int], dict[int, int]]:
    """Split count changes into those for values below and from a boundary.

    Close the lower part and reopen the upper part at the boundary, so that
    each part describes its own values and has a count of zero elsewhere.
    """
    below: dict[int, int] = {}
    above: dict[int, int] = {}
    for value, change in changes.items():
        (below if value < boundary else above)[value] = change
    count = sum(below.values())
    below[boundary] = -count
    above[boundary] = above.get(boundary, 0) + count
    return below, above


def run_on_changes(instruction: Instruction, changes: dict[int, int]) -> dict[int, int]:
    """Return the count changes after every value runs an instruction."""
    sign, offset, comparison, threshold = instruction
    kept: dict[int, int] = {}
    moved = changes
    if comparison == "<":
        moved, kept = split_changes(changes, threshold)
    elif comparison == ">":
        kept, moved = split_changes(changes, threshold + 1)

    # Reflection swaps the ends of each range. A range that began at `value`
    # now ends at `offset - value`, so its count drops one position later.
    shift = offset if sign == 1 else offset + 1
    for value, change in moved.items():
        new_value = sign * value + shift
        kept[new_value] = kept.get(new_value, 0) + sign * change
    return kept


def part_one(text: str) -> int:
    """Return the location ID reported for the item number of pi."""
    acc = ITEM_NUMBER
    for instruction in parse_program(text):
        acc = instruction.run(acc)
    return acc


def part_two(text: str) -> int:
    """Return how many location IDs produce the item number of pi.

    Run every possible location ID at once, tracking how many of them hold
    each accumulator value. Store only the values where that count changes, so
    the count at a value is the sum of all changes at or below it. Each
    instruction adds at most one such value, giving `O(n^2)` time for `n`
    instructions however many locations match.
    """
    program = parse_program(text)
    # An instruction changes the magnitude of the accumulator by at most
    # abs(offset), so no location beyond this limit can reach the item number.
    limit = ITEM_NUMBER + sum(abs(step.offset) for step in program)
    changes = {-limit: 1, limit + 1: -1}
    for instruction in program:
        changes = run_on_changes(instruction, changes)
    return sum(change for value, change in changes.items() if value <= ITEM_NUMBER)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
