"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import sys
from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from operator import itemgetter
from pathlib import Path
from typing import Literal

type Comparison = Literal["<", ">"]
type Interval = tuple[int, int]
type Op = Literal["add", "sub"]

PI_ITEM_ID = 2026


@dataclass(frozen=True, slots=True)
class Guard:
    """Comparison guard controlling whether an instruction executes."""

    cmp: Comparison
    threshold: int

    def holds(self, acc: int) -> bool:
        """Return whether the accumulator satisfies this guard.

        Args:
            acc: Current accumulator value.

        Returns:
            True if the guarded instruction should execute.
        """
        if self.cmp == "<":
            return acc < self.threshold
        return acc > self.threshold


@dataclass(frozen=True, slots=True)
class Instruction:
    """Single warehouse logistics assembly instruction."""

    op: Op
    operand: int
    guard: Guard | None = None

    def apply(self, acc: int) -> int:
        """Execute this instruction on the accumulator.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value after evaluating any guard.
        """
        if self.guard is not None and not self.guard.holds(acc):
            return acc
        if self.op == "add":
            return acc + self.operand
        return self.operand - acc

    def _invert(self, intervals: list[Interval]) -> list[Interval]:
        """Compute the unconditional preimage of sorted disjoint intervals.

        Args:
            intervals: Sorted, disjoint, non-adjacent closed output intervals.

        Returns:
            Sorted, disjoint, non-adjacent closed input intervals.
        """
        operand = self.operand
        if self.op == "add":
            return [(lo - operand, hi - operand) for lo, hi in intervals]
        return [(operand - hi, operand - lo) for lo, hi in reversed(intervals)]

    def preimage(self, intervals: list[Interval]) -> list[Interval]:
        """Compute the exact sorted disjoint preimage of closed intervals.

        Maps sorted, non-adjacent closed integer intervals [lo, hi] of outputs
        to the sorted, non-adjacent closed intervals of inputs that produce
        them under this instruction.

        Args:
            intervals: Sorted, disjoint, non-adjacent closed output intervals.

        Returns:
            Sorted, disjoint, non-adjacent closed input intervals.
        """
        if not intervals:
            return []

        inverted = self._invert(intervals)
        if self.guard is None:
            return inverted

        # A guard splits Z into two disjoint half-lines around threshold: one
        # where the operation executes (inverted) and one where acc passes
        # through unchanged.
        threshold = self.guard.threshold
        if self.guard.cmp == "<":
            lower = _clip_at_most(inverted, threshold - 1)
            upper = _clip_at_least(intervals, threshold)
        else:
            lower = _clip_at_most(intervals, threshold)
            upper = _clip_at_least(inverted, threshold + 1)
        return _join_halves(lower, upper)


def _clip_at_most(intervals: list[Interval], upper: int) -> list[Interval]:
    """Intersect sorted disjoint intervals with (-inf, upper].

    Args:
        intervals: Sorted, disjoint closed intervals.
        upper: Inclusive upper bound.

    Returns:
        Sorted, disjoint closed intervals contained in (-inf, upper].
    """
    # Intervals are sorted by lo, so only the last kept interval can straddle
    # upper.
    end = bisect_right(intervals, upper, key=itemgetter(0))
    if end == 0:
        return []
    clipped = intervals[:end]
    lo, hi = clipped[-1]
    if hi > upper:
        clipped[-1] = (lo, upper)
    return clipped


def _clip_at_least(intervals: list[Interval], lower: int) -> list[Interval]:
    """Intersect sorted disjoint intervals with [lower, +inf).

    Args:
        intervals: Sorted, disjoint closed intervals.
        lower: Inclusive lower bound.

    Returns:
        Sorted, disjoint closed intervals contained in [lower, +inf).
    """
    # Disjoint sorted intervals also have strictly increasing hi values, so
    # only the first kept interval can straddle lower.
    start = bisect_left(intervals, lower, key=itemgetter(1))
    if start == len(intervals):
        return []
    clipped = intervals[start:]
    lo, hi = clipped[0]
    if lo < lower:
        clipped[0] = (lower, hi)
    return clipped


def _join_halves(lower: list[Interval], upper: list[Interval]) -> list[Interval]:
    """Concatenate two disjoint sorted halves, merging a touching seam.

    Args:
        lower: Sorted, non-adjacent intervals strictly below upper.
        upper: Sorted, non-adjacent intervals strictly above lower.

    Returns:
        Combined sorted, non-adjacent intervals.
    """
    if not lower:
        return upper
    if not upper:
        return lower
    # Each half is already internally non-adjacent because both branches are
    # integer isometries, so only the boundary pair can become adjacent.
    if lower[-1][1] + 1 == upper[0][0]:
        seam = (lower[-1][0], upper[0][1])
        return [*lower[:-1], seam, *upper[1:]]
    return lower + upper


def parse_instruction(line: str) -> Instruction:
    """Parse a single non-empty assembly line into an Instruction.

    Args:
        line: Single logistics assembly instruction line.

    Returns:
        Parsed instruction with any optional guard.

    Raises:
        ValueError: If the line does not match the assembly grammar.
    """
    match line.split():
        case ["acc", "=", "acc", "+", raw_operand, *rest]:
            op: Op = "add"
        case ["acc", "=", raw_operand, "-", "acc", *rest]:
            op = "sub"
        case _:
            raise ValueError(f"Invalid instruction: {line!r}")

    match rest:
        case []:
            cmp_op: Comparison | None = None
            raw_threshold: str | None = None
        case ["if", "acc", "<", raw_threshold]:
            cmp_op = "<"
        case ["if", "acc", ">", raw_threshold]:
            cmp_op = ">"
        case _:
            raise ValueError(f"Invalid instruction: {line!r}")

    try:
        operand = int(raw_operand)
        guard = (
            Guard(cmp_op, int(raw_threshold))
            if cmp_op is not None and raw_threshold is not None
            else None
        )
    except ValueError as exc:
        raise ValueError(f"Invalid instruction: {line!r}") from exc

    return Instruction(op, operand, guard)


def parse_program(text: str) -> list[Instruction]:
    """Parse puzzle input text into a sequence of instructions.

    Args:
        text: Raw multiline logistics program text.

    Returns:
        Ordered list of parsed instructions.

    Raises:
        ValueError: If any non-empty line does not match the assembly grammar.
    """
    return [
        parse_instruction(line)
        for raw_line in text.splitlines()
        if (line := raw_line.strip())
    ]


def run_program(instructions: Sequence[Instruction], start: int) -> int:
    """Execute instructions sequentially from a starting accumulator value.

    Args:
        instructions: Ordered sequence of instructions to run.
        start: Initial accumulator value.

    Returns:
        Final accumulator value after all instructions finish.
    """
    acc = start
    for instr in instructions:
        acc = instr.apply(acc)
    return acc


def find_preimage(instructions: Sequence[Instruction], target: int) -> list[Interval]:
    """Find all input intervals that evaluate to target under the program.

    Args:
        instructions: Ordered sequence of instructions.
        target: Desired final accumulator value.

    Returns:
        Sorted, disjoint, non-adjacent closed intervals of matching inputs.
    """
    intervals: list[Interval] = [(target, target)]
    for instr in reversed(instructions):
        intervals = instr.preimage(intervals)
    return intervals


def part_one(text: str) -> int:
    """Compute the location ID for item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Final accumulator value after running the program on 2026.
    """
    instructions = parse_program(text)
    return run_program(instructions, PI_ITEM_ID)


def part_two(text: str) -> int:
    """Count all integer location IDs that produce item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Number of integer inputs whose program output equals 2026.
    """
    instructions = parse_program(text)
    intervals = find_preimage(instructions, PI_ITEM_ID)
    return sum(hi - lo + 1 for lo, hi in intervals)


def main() -> None:
    """Run both parts on the puzzle input file."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("input.txt")
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
