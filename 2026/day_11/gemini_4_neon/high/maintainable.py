"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import NamedTuple

PI_ITEM_NUMBER = 2026

INSTRUCTION_RE = re.compile(
    r"acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<cmp>[<>]) (?P<threshold>-?\d+))?"
)


class Interval(NamedTuple):
    """Non-empty closed integer interval [low, high]."""

    low: int
    high: int

    @property
    def size(self) -> int:
        """Return the number of integers contained in this interval."""
        return self.high - self.low + 1


def clip_at_most(
    intervals: Sequence[Interval],
    upper_bound: int,
) -> list[Interval]:
    """Intersect sorted, disjoint intervals with (-inf, upper_bound].

    Args:
        intervals: Sorted, disjoint, non-adjacent closed intervals.
        upper_bound: Maximum integer value to keep (inclusive).

    Returns:
        Sorted, disjoint, non-adjacent intervals bounded above by
        upper_bound.
    """
    clipped: list[Interval] = []
    for low, high in intervals:
        if low > upper_bound:
            break
        clipped.append(Interval(low, min(high, upper_bound)))
    return clipped


def clip_at_least(
    intervals: Sequence[Interval],
    lower_bound: int,
) -> list[Interval]:
    """Intersect sorted, disjoint intervals with [lower_bound, +inf).

    Args:
        intervals: Sorted, disjoint, non-adjacent closed intervals.
        lower_bound: Minimum integer value to keep (inclusive).

    Returns:
        Sorted, disjoint, non-adjacent intervals bounded below by
        lower_bound.
    """
    return [
        Interval(max(low, lower_bound), high)
        for low, high in intervals
        if high >= lower_bound
    ]


def join_disjoint_halves(
    lower: Sequence[Interval],
    upper: Sequence[Interval],
) -> list[Interval]:
    """Concatenate two sorted interval sequences separated by a split point.

    Assumes every value in ``lower`` is strictly less than every value in
    ``upper``, and that each sequence is sorted, disjoint, and non-adjacent.
    Merges the two boundary intervals when they touch.

    Args:
        lower: Intervals strictly below the split point.
        upper: Intervals strictly above the split point.

    Returns:
        Combined sorted, disjoint, non-adjacent interval list.
    """
    if not lower:
        return list(upper)
    if not upper:
        return list(lower)
    if lower[-1].high + 1 == upper[0].low:
        merged = Interval(lower[-1].low, upper[0].high)
        return [*lower[:-1], merged, *upper[1:]]
    return [*lower, *upper]


class Op(StrEnum):
    """Supported accumulator update operations."""

    ADD = "add"
    SUBTRACT_FROM = "subtract_from"


class Comparison(StrEnum):
    """Supported guard comparison operators."""

    LT = "<"
    GT = ">"


@dataclass(frozen=True, slots=True)
class Guard:
    """Optional comparison guard on an assembly instruction."""

    op: Comparison
    threshold: int

    def matches(self, acc: int) -> bool:
        """Check whether the accumulator satisfies this guard.

        Args:
            acc: Current accumulator value.

        Returns:
            True if the guarded instruction should execute.
        """
        if self.op is Comparison.LT:
            return acc < self.threshold
        return acc > self.threshold

    def select_branches(
        self,
        taken: Sequence[Interval],
        untaken: Sequence[Interval],
    ) -> list[Interval]:
        """Combine preimage intervals from taken and untaken guard regions.

        Partitions the integer line at ``self.threshold`` so inputs matching
        the guard come from ``taken`` and remaining inputs come from
        ``untaken``.

        Args:
            taken: Preimage intervals assuming the instruction executes.
            untaken: Preimage intervals assuming the instruction is skipped.

        Returns:
            Sorted, disjoint, non-adjacent union of both half-line regions.
        """
        if self.op is Comparison.LT:
            # Guard matches x <= threshold - 1; untaken is x >= threshold.
            lower = clip_at_most(taken, self.threshold - 1)
            upper = clip_at_least(untaken, self.threshold)
        else:
            # Untaken is x <= threshold; guard matches x >= threshold + 1.
            lower = clip_at_most(untaken, self.threshold)
            upper = clip_at_least(taken, self.threshold + 1)
        return join_disjoint_halves(lower, upper)


@dataclass(frozen=True, slots=True)
class Instruction:
    """Single warehouse logistics assembly instruction."""

    op: Op
    operand: int
    guard: Guard | None = None

    def apply(self, acc: int) -> int:
        """Evaluate this instruction on the accumulator.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value after checking any guard condition.
        """
        if self.guard is not None and not self.guard.matches(acc):
            return acc
        if self.op is Op.ADD:
            return acc + self.operand
        return self.operand - acc

    def _invert_operation(
        self,
        intervals: Sequence[Interval],
    ) -> list[Interval]:
        """Invert the unconditional arithmetic operation over intervals.

        Both ``acc + X`` and ``X - acc`` are isometries on the integers, so
        they preserve disjointness and non-adjacency. Subtraction reverses
        order, so intervals are traversed in reverse to stay sorted.
        """
        operand = self.operand
        if self.op is Op.ADD:
            return [Interval(low - operand, high - operand) for low, high in intervals]
        return [
            Interval(operand - high, operand - low) for low, high in reversed(intervals)
        ]

    def preimage(self, intervals: Sequence[Interval]) -> list[Interval]:
        """Compute the exact preimage of output intervals under this step.

        Args:
            intervals: Sorted, disjoint, non-adjacent closed output intervals.

        Returns:
            Sorted, disjoint, non-adjacent closed input intervals whose
            outputs fall in ``intervals``.
        """
        taken = self._invert_operation(intervals)
        if self.guard is None:
            return taken
        return self.guard.select_branches(taken=taken, untaken=intervals)


def parse_instruction(line: str) -> Instruction:
    """Parse a single non-empty assembly instruction line.

    Args:
        line: Stripped instruction text.

    Returns:
        Parsed instruction.

    Raises:
        ValueError: If the line does not match the assembly grammar.
    """
    match = INSTRUCTION_RE.fullmatch(line)
    if match is None:
        raise ValueError(f"Invalid instruction: {line!r}")

    add_val = match.group("add")
    sub_val = match.group("sub")
    if add_val is not None:
        op, operand = Op.ADD, int(add_val)
    elif sub_val is not None:
        op, operand = Op.SUBTRACT_FROM, int(sub_val)
    else:
        raise ValueError(f"Invalid instruction: {line!r}")

    cmp_op = match.group("cmp")
    threshold_val = match.group("threshold")
    guard = (
        Guard(Comparison(cmp_op), int(threshold_val))
        if cmp_op is not None and threshold_val is not None
        else None
    )
    return Instruction(op=op, operand=operand, guard=guard)


def parse_program(text: str) -> list[Instruction]:
    """Parse multiline warehouse logistics program text into instructions.

    Args:
        text: Raw multiline logistics program text.

    Returns:
        Ordered list of parsed instructions.

    Raises:
        ValueError: If any non-empty line is not a valid instruction.
    """
    instructions: list[Instruction] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            instructions.append(parse_instruction(line))
        except ValueError as exc:
            raise ValueError(f"Line {line_no}: {exc}") from exc
    return instructions


def run_program(instructions: Sequence[Instruction], start: int) -> int:
    """Execute instructions sequentially from a starting accumulator value.

    Args:
        instructions: Ordered instructions to run.
        start: Initial accumulator value.

    Returns:
        Final accumulator value after all instructions finish.
    """
    acc = start
    for instr in instructions:
        acc = instr.apply(acc)
    return acc


def program_preimage(
    instructions: Sequence[Instruction],
    target: int,
) -> list[Interval]:
    """Find all integer inputs whose program output equals ``target``.

    Propagates the target output singleton backwards through each instruction
    in reverse order as a sorted, disjoint, non-adjacent list of intervals.

    Args:
        instructions: Ordered program instructions.
        target: Desired final accumulator value.

    Returns:
        Sorted, disjoint, non-adjacent closed intervals of matching inputs.
    """
    intervals = [Interval(target, target)]
    for instr in reversed(instructions):
        intervals = instr.preimage(intervals)
    return intervals


def part_one(text: str) -> int:
    """Compute the location ID reported for item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Final accumulator value after running the program on 2026.
    """
    return run_program(parse_program(text), PI_ITEM_NUMBER)


def part_two(text: str) -> int:
    """Count all integer location IDs that produce item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Number of integer inputs whose program output equals 2026.
    """
    intervals = program_preimage(parse_program(text), PI_ITEM_NUMBER)
    return sum(interval.size for interval in intervals)


def main() -> None:
    """Run the solution on the puzzle input file."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    print(f"Part 2: {part_two(text)}")


if __name__ == "__main__":
    main()
