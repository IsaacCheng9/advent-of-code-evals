"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

type ArithmeticOp = Literal["add", "sub"]
type ComparisonOp = Literal["<", ">"]
type Interval = tuple[int, int]

TARGET_ITEM_ID = 2026

INSTRUCTION_RE = re.compile(
    r"^acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<guard_op>[<>]) (?P<guard_threshold>-?\d+))?$"
)


@dataclass(frozen=True, slots=True)
class Guard:
    """Comparison guard controlling whether an instruction executes."""

    op: ComparisonOp
    threshold: int

    def matches(self, acc: int) -> bool:
        """Check whether the accumulator satisfies this guard.

        Args:
            acc: Current accumulator value.

        Returns:
            True if the instruction should execute for acc.
        """
        if self.op == "<":
            return acc < self.threshold
        return acc > self.threshold

    def clip_taken(self, low: int, high: int) -> Interval | None:
        """Restrict a closed interval to values where this guard is true.

        Args:
            low: Inclusive lower bound.
            high: Inclusive upper bound.

        Returns:
            Non-empty clipped interval, or None if the intersection is empty.
        """
        if self.op == "<":
            clipped_high = min(high, self.threshold - 1)
            return (low, clipped_high) if low <= clipped_high else None
        clipped_low = max(low, self.threshold + 1)
        return (clipped_low, high) if clipped_low <= high else None

    def clip_skipped(self, low: int, high: int) -> Interval | None:
        """Restrict a closed interval to values where this guard is false.

        Args:
            low: Inclusive lower bound.
            high: Inclusive upper bound.

        Returns:
            Non-empty clipped interval, or None if the intersection is empty.
        """
        if self.op == "<":
            clipped_low = max(low, self.threshold)
            return (clipped_low, high) if clipped_low <= high else None
        clipped_high = min(high, self.threshold)
        return (low, clipped_high) if low <= clipped_high else None


@dataclass(frozen=True, slots=True)
class Instruction:
    """Single accumulator instruction with an optional comparison guard."""

    op: ArithmeticOp
    value: int
    guard: Guard | None = None

    def apply(self, acc: int) -> int:
        """Apply this instruction to the accumulator if its guard passes.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value.
        """
        if self.guard is not None and not self.guard.matches(acc):
            return acc
        if self.op == "add":
            return acc + self.value
        return self.value - acc

    def _invert_operation(self, low: int, high: int) -> Interval:
        """Return the preimage of [low, high] under the arithmetic operation."""
        if self.op == "add":
            return (low - self.value, high - self.value)
        return (self.value - high, self.value - low)

    def invert_intervals(self, intervals: Sequence[Interval]) -> list[Interval]:
        """Compute the preimage of closed integer intervals under this step.

        Args:
            intervals: Disjoint closed intervals [low, high] of
                post-instruction accumulator values.

        Returns:
            Unsorted list of non-empty closed preimage intervals.
        """
        if self.guard is None:
            return [self._invert_operation(low, high) for low, high in intervals]

        # A pre-instruction value reaches [low, high] either by satisfying the
        # guard and transforming into [low, high], or by failing the guard and
        # staying unchanged inside [low, high].
        preimages: list[Interval] = []
        for low, high in intervals:
            inv_low, inv_high = self._invert_operation(low, high)
            if (taken := self.guard.clip_taken(inv_low, inv_high)) is not None:
                preimages.append(taken)
            if (skipped := self.guard.clip_skipped(low, high)) is not None:
                preimages.append(skipped)
        return preimages


def _parse_instruction(line: str, line_no: int) -> Instruction:
    """Parse a single non-empty assembly line into an Instruction.

    Args:
        line: Stripped instruction text.
        line_no: 1-based line number for error reporting.

    Returns:
        Parsed Instruction instance.

    Raises:
        ValueError: If the line does not match the instruction syntax.
    """
    match = INSTRUCTION_RE.match(line)
    if match is None:
        raise ValueError(f"Invalid instruction on line {line_no}: {line!r}")

    if (add_val := match.group("add")) is not None:
        op: ArithmeticOp = "add"
        value = int(add_val)
    else:
        op = "sub"
        value = int(match.group("sub"))

    guard: Guard | None = None
    if (guard_op := match.group("guard_op")) is not None:
        comparison: ComparisonOp = "<" if guard_op == "<" else ">"
        guard = Guard(op=comparison, threshold=int(match.group("guard_threshold")))

    return Instruction(op=op, value=value, guard=guard)


def parse_program(text: str) -> list[Instruction]:
    """Parse warehouse logistics assembly text into instructions.

    Args:
        text: Raw puzzle input text.

    Returns:
        List of parsed instructions in execution order.

    Raises:
        ValueError: If any non-empty line does not match the instruction syntax.
    """
    return [
        _parse_instruction(line, line_no)
        for line_no, raw_line in enumerate(text.splitlines(), start=1)
        if (line := raw_line.strip())
    ]


def run_program(instructions: Sequence[Instruction], initial_acc: int) -> int:
    """Execute instructions sequentially starting from an initial accumulator.

    Args:
        instructions: Instructions to run from top to bottom.
        initial_acc: Starting value for the accumulator.

    Returns:
        Final accumulator value after all instructions have executed.
    """
    acc = initial_acc
    for instruction in instructions:
        acc = instruction.apply(acc)
    return acc


def merge_intervals(intervals: Iterable[Interval]) -> list[Interval]:
    """Merge overlapping or adjacent closed integer intervals.

    Args:
        intervals: Closed intervals [low, high] with low <= high.

    Returns:
        Sorted list of disjoint, non-adjacent closed intervals.
    """
    ordered = sorted(intervals)
    if not ordered:
        return []

    merged: list[Interval] = [ordered[0]]
    for low, high in ordered[1:]:
        prev_low, prev_high = merged[-1]
        if low <= prev_high + 1:
            if high > prev_high:
                merged[-1] = (prev_low, high)
        else:
            merged.append((low, high))
    return merged


def find_preimage_intervals(
    instructions: Sequence[Instruction], target: int
) -> list[Interval]:
    """Find all initial accumulator values that yield a target output.

    Propagate the target set backwards through each instruction as a union of
    disjoint closed integer intervals, merging adjacent intervals after every
    step.

    Args:
        instructions: Instructions in forward execution order.
        target: Desired final accumulator value.

    Returns:
        Sorted list of disjoint closed intervals containing all valid inputs.
    """
    intervals: list[Interval] = [(target, target)]
    for instruction in reversed(instructions):
        intervals = merge_intervals(instruction.invert_intervals(intervals))
        if not intervals:
            break
    return intervals


def part_one(text: str) -> int:
    """Compute the location ID for the target item.

    Args:
        text: Raw puzzle input text.

    Returns:
        Final accumulator value starting from TARGET_ITEM_ID.
    """
    return run_program(parse_program(text), initial_acc=TARGET_ITEM_ID)


def part_two(text: str) -> int:
    """Count all location IDs that produce the target item number.

    Args:
        text: Raw puzzle input text.

    Returns:
        Number of integer inputs that evaluate to TARGET_ITEM_ID.
    """
    intervals = find_preimage_intervals(parse_program(text), target=TARGET_ITEM_ID)
    return sum(high - low + 1 for low, high in intervals)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
