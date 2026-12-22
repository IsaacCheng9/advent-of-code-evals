"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026
INSTRUCTION_PATTERN = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<subtract_from>-?\d+) - acc)"
    r"(?: if acc (?P<comparison>[<>]) (?P<threshold>-?\d+))?"
)

# Map each accumulator value to the change in location count at that value. The
# number of locations that reach a value is the sum of all changes up to it.
type CountChanges = dict[int, int]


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


def split_changes(changes: CountChanges, cut: int) -> tuple[CountChanges, CountChanges]:
    """Split counts into those for values below the cut and those from it up."""
    below = {value: change for value, change in changes.items() if value < cut}
    above = {value: change for value, change in changes.items() if value >= cut}
    # Close the range spanning the cut on one side and reopen it on the other.
    count_at_cut = sum(below.values())
    below[cut] = -count_at_cut
    above[cut] = above.get(cut, 0) + count_at_cut
    return below, above


def run_on_counts(instruction: Instruction, changes: CountChanges) -> CountChanges:
    """Run an instruction on every accumulator value at once."""
    sign, offset, comparison, threshold = instruction
    if comparison == "<":
        affected, unaffected = split_changes(changes, threshold)
    elif comparison == ">":
        unaffected, affected = split_changes(changes, threshold + 1)
    else:
        affected, unaffected = changes, {}

    result = defaultdict(int, unaffected)
    for value, change in affected.items():
        if sign == 1:
            result[value + offset] += change
        else:
            # Reflection swaps range starts and ends. Ends are exclusive, so
            # the boundary moves by one and its change is negated.
            result[offset - value + 1] -= change
    return result


def part_one(text: str) -> int:
    """Return the location ID reported for the item number of pi."""
    acc = ITEM_NUMBER
    for instruction in parse_program(text):
        acc = instruction.run(acc)
    return acc


def part_two(text: str) -> int:
    """Return how many location IDs produce the item number of pi.

    Push every candidate location through the program together, tracking how
    many reach each accumulator value. Each instruction adds at most two
    boundaries, so this takes `O(n^2)` time for `n` instructions regardless
    of how many locations match.
    """
    program = parse_program(text)
    # An instruction changes the magnitude of the accumulator by at most
    # abs(offset), so no location beyond this limit can reach the item number.
    limit = ITEM_NUMBER + sum(abs(step.offset) for step in program)
    changes: CountChanges = {-limit: 1, limit + 1: -1}
    for instruction in program:
        changes = run_on_counts(instruction, changes)
    return sum(change for value, change in changes.items() if value <= ITEM_NUMBER)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
