"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
import sys
from dataclasses import dataclass
from pathlib import Path

ITEM = 2026
INSTRUCTION = re.compile(
    r"acc = (?:acc \+ (-?\d+)|(-?\d+) - acc)(?: if acc ([<>]) (-?\d+))?"
)


@dataclass(frozen=True, slots=True)
class Instruction:
    """Represent an operation guarded by x < cut, x >= cut, or no guard."""

    operand: int
    reflect: bool
    cut: int | None
    take_lower: bool

    def applies(self, value: int) -> bool:
        """Return whether the instruction runs for this accumulator value."""
        return self.cut is None or (value < self.cut) == self.take_lower

    def map_cut(self, stop: int) -> int:
        """Map the boundary of x < stop through the unguarded operation.

        Subtraction maps x <= stop - 1 to y >= operand - stop + 1.
        """
        return self.operand - stop + 1 if self.reflect else stop + self.operand


def _parse(text: str) -> list[Instruction]:
    """Parse the program and normalise strict comparisons to integer cuts.

    Args:
        text: One instruction per line.

    Returns:
        Instructions in execution order.

    Raises:
        ValueError: If a non-blank line is malformed.
    """
    program = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        match = INSTRUCTION.fullmatch(line)
        if not match:
            raise ValueError(f"Invalid instruction: {line!r}")
        add, subtract, comparison, threshold = match.groups()
        cut = None
        if threshold is not None:
            cut = int(threshold) + (comparison == ">")
        program.append(
            Instruction(
                operand=int(add or subtract),
                reflect=subtract is not None,
                cut=cut,
                take_lower=comparison == "<",
            )
        )
    return program


def part_one(text: str) -> int:
    """Run the program with item 2026 as the initial accumulator.

    Args:
        text: Warehouse program.

    Returns:
        Final accumulator value.
    """
    acc = ITEM
    for op in _parse(text):
        if op.applies(acc):
            acc = op.operand - acc if op.reflect else acc + op.operand
    return acc


def part_two(text: str) -> int:
    """Count all locations that produce item 2026.

    Track the number of valid inputs for each program suffix. Each guard
    needs two counts below a boundary in the next suffix. Each query follows
    one boundary through the program, so n instructions take O(n^2) time and
    O(n) space regardless of how fragmented the valid locations become.

    Args:
        text: Warehouse program.

    Returns:
        Number of integer starting values that finish at 2026.
    """
    program = _parse(text)
    totals = [0] * (len(program) + 1)
    totals[-1] = 1  # Only 2026 succeeds for the empty suffix.

    def count_below(start: int, stop: int) -> int:
        """Count inputs below stop that succeed from instruction start.

        Keep the answer as offset + sign * (valid inputs below the current
        boundary). A reflection replaces a prefix count by its complement.
        """
        offset, sign = 0, 1
        for i in range(start, len(program)):
            op = program[i]
            if op.cut is not None and stop > op.cut:
                # Above the cut, the entire lower branch is included. Correct
                # for using the upper branch on both sides by the net change
                # in the total number of valid inputs.
                offset += sign * (totals[i] - totals[i + 1])

            if op.applies(stop - 1):
                stop = op.map_cut(stop)
                if op.reflect:
                    offset += sign * totals[i + 1]
                    sign = -sign
        return offset + sign * (ITEM < stop)

    for i in reversed(range(len(program))):
        op = program[i]
        total = totals[i + 1]
        if op.cut is None:
            totals[i] = total
            continue

        # Both operations are bijections. Replace just the guarded side of
        # the identity map, using complementary counts for an upper guard.
        below_if_skipped = count_below(i + 1, op.cut)
        below_if_taken = count_below(i + 1, op.map_cut(op.cut))
        if op.reflect:
            below_if_taken = total - below_if_taken

        if op.take_lower:
            totals[i] = below_if_taken + (total - below_if_skipped)
        else:
            totals[i] = below_if_skipped + (total - below_if_taken)

    return totals[0]


if __name__ == "__main__":
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("input.txt")
    )
    text = path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")
