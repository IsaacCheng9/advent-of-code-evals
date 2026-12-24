"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

ITEM_NUMBER = 2026


class Instruction(NamedTuple):
    """Represent `acc = sign * acc + offset` with an optional condition.

    A condition splits the number line into values below `cut` and values from
    `cut` upwards. The instruction runs only on the side that `runs_below`
    selects, or on every value if `cut` is None.
    """

    sign: int
    offset: int
    cut: int | None
    runs_below: bool


def parse_instruction(line: str) -> Instruction:
    """Parse a single line of the logistics software.

    Raises:
        ValueError: If the line is not a valid instruction.
    """
    match line.split():
        case ["acc", "=", "acc", "+", offset, *condition]:
            sign = 1
        case ["acc", "=", offset, "-", "acc", *condition]:
            sign = -1
        case _:
            raise ValueError(f"Invalid instruction: {line!r}")

    match condition:
        case []:
            return Instruction(sign, int(offset), None, False)
        case ["if", "acc", "<", threshold]:
            return Instruction(sign, int(offset), int(threshold), True)
        case ["if", "acc", ">", threshold]:
            return Instruction(sign, int(offset), int(threshold) + 1, False)
        case _:
            raise ValueError(f"Invalid condition: {line!r}")


def parse_program(text: str) -> list[Instruction]:
    """Parse one instruction per line."""
    return [parse_instruction(line) for line in text.strip().splitlines()]


def part_one(text: str) -> int:
    """Return the location ID reported for the item number of pi."""
    acc = ITEM_NUMBER
    for sign, offset, cut, runs_below in parse_program(text):
        if cut is None or (acc < cut) == runs_below:
            acc = sign * acc + offset
    return acc


def apply_to_counts(
    instruction: Instruction, changes: dict[int, int]
) -> dict[int, int]:
    """Move the counts of all accumulator values through an instruction.

    Args:
        instruction: The instruction to run on every value.
        changes: How much the count rises at each value relative to the value
            before it, so a prefix sum gives the count at any value.

    Returns:
        The changes in count after the instruction has run.
    """
    sign, offset, cut, runs_below = instruction
    moved = list(changes.items())
    new_changes: defaultdict[int, int] = defaultdict(int)

    if cut is not None:
        below = [(value, change) for value, change in moved if value < cut]
        above = [(value, change) for value, change in moved if value >= cut]
        # End the lower side at the cut and restart the upper side from there,
        # so that each side can move independently.
        count_at_cut = sum(change for _, change in below)
        below.append((cut, -count_at_cut))
        above.append((cut, count_at_cut))
        moved, unmoved = (below, above) if runs_below else (above, below)
        for value, change in unmoved:
            new_changes[value] += change

    # A change sits between value - 1 and value. Reflection swaps those two, so
    # the change lands one higher than the reflected value and flips its sign.
    shift = offset if sign == 1 else offset + 1
    for value, change in moved:
        new_changes[sign * value + shift] += sign * change
    return {value: change for value, change in new_changes.items() if change}


def part_two(text: str) -> int:
    """Return how many location IDs produce the item number of pi.

    Push every possible location ID through the program at once, tracking how
    many of them reach each accumulator value. Each instruction adds at most
    two changes in count, so the work is O(n^2) in the program length however
    many locations match.
    """
    program = parse_program(text)
    # An instruction changes the magnitude of the accumulator by at most
    # abs(offset), so no location beyond this limit can reach the item number.
    limit = ITEM_NUMBER + sum(abs(step.offset) for step in program)
    changes = {-limit: 1, limit + 1: -1}
    for instruction in program:
        changes = apply_to_counts(instruction, changes)
    return sum(change for value, change in changes.items() if value <= ITEM_NUMBER)


if __name__ == "__main__":
    puzzle_input = (Path(__file__).parents[2] / "input.txt").read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
