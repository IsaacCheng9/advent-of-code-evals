"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

INSTRUCTION_RE = re.compile(
    r"^acc = (?:acc \+ (-?\d+)|(-?\d+) - acc)(?: if acc ([<>]) (-?\d+))?$"
)


@dataclass(frozen=True, slots=True)
class Instruction:
    """Single accumulator instruction with an optional comparison guard."""

    op: Literal["add", "sub"]
    value: int
    cond_op: Literal["<", ">"] | None = None
    cond_value: int | None = None

    def apply(self, acc: int) -> int:
        """Apply this instruction to the accumulator if its guard passes.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value.
        """
        if (
            self.cond_op == "<"
            and self.cond_value is not None
            and not (acc < self.cond_value)
        ):
            return acc
        if (
            self.cond_op == ">"
            and self.cond_value is not None
            and not (acc > self.cond_value)
        ):
            return acc

        if self.op == "add":
            return acc + self.value
        return self.value - acc

    def invert_intervals(
        self, intervals: list[tuple[int, int]]
    ) -> list[tuple[int, int]]:
        """Compute the preimage of closed integer intervals under this step.

        Args:
            intervals: Sorted, disjoint closed intervals [low, high] of
                post-instruction accumulator values.

        Returns:
            Unsorted list of non-empty closed preimage intervals.
        """
        v = self.value
        if self.cond_op is None:
            if self.op == "add":
                return [(low - v, high - v) for low, high in intervals]
            return [(v - high, v - low) for low, high in intervals]

        assert self.cond_value is not None
        y = self.cond_value
        preimages: list[tuple[int, int]] = []

        if self.cond_op == "<":
            upper_guard = y - 1
            if self.op == "add":
                for low, high in intervals:
                    taken_high = min(high - v, upper_guard)
                    if low - v <= taken_high:
                        preimages.append((low - v, taken_high))
                    skip_low = max(low, y)
                    if skip_low <= high:
                        preimages.append((skip_low, high))
            else:
                for low, high in intervals:
                    taken_high = min(v - low, upper_guard)
                    if v - high <= taken_high:
                        preimages.append((v - high, taken_high))
                    skip_low = max(low, y)
                    if skip_low <= high:
                        preimages.append((skip_low, high))
        else:
            lower_guard = y + 1
            if self.op == "add":
                for low, high in intervals:
                    taken_low = max(low - v, lower_guard)
                    if taken_low <= high - v:
                        preimages.append((taken_low, high - v))
                    skip_high = min(high, y)
                    if low <= skip_high:
                        preimages.append((low, skip_high))
            else:
                for low, high in intervals:
                    taken_low = max(v - high, lower_guard)
                    if taken_low <= v - low:
                        preimages.append((taken_low, v - low))
                    skip_high = min(high, y)
                    if low <= skip_high:
                        preimages.append((low, skip_high))

        return preimages


def parse_program(text: str) -> list[Instruction]:
    """Parse warehouse logistics assembly text into instructions.

    Args:
        text: Raw puzzle input text.

    Returns:
        List of parsed instructions in execution order.

    Raises:
        ValueError: If any non-empty line does not match the instruction syntax.
    """
    instructions: list[Instruction] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        match = INSTRUCTION_RE.match(line)
        if match is None:
            raise ValueError(f"Invalid instruction on line {line_no}: {line!r}")

        add_val, sub_val, cond_op, cond_val = match.groups()
        if add_val is not None:
            op: Literal["add", "sub"] = "add"
            value = int(add_val)
        else:
            op = "sub"
            value = int(sub_val)

        if cond_op is not None and cond_val is not None:
            guard_op: Literal["<", ">"] | None = "<" if cond_op == "<" else ">"
            guard_val: int | None = int(cond_val)
        else:
            guard_op = None
            guard_val = None

        instructions.append(
            Instruction(
                op=op,
                value=value,
                cond_op=guard_op,
                cond_value=guard_val,
            )
        )
    return instructions


def run_program(instructions: list[Instruction], initial_acc: int) -> int:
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


def merge_intervals(
    intervals: list[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Merge overlapping or adjacent closed integer intervals.

    Args:
        intervals: Closed intervals [low, high] with low <= high.

    Returns:
        Sorted list of disjoint, non-adjacent closed intervals.
    """
    if not intervals:
        return []
    intervals.sort()
    merged: list[tuple[int, int]] = [intervals[0]]
    for low, high in intervals[1:]:
        prev_low, prev_high = merged[-1]
        if low <= prev_high + 1:
            if high > prev_high:
                merged[-1] = (prev_low, high)
        else:
            merged.append((low, high))
    return merged


def find_preimage_intervals(
    instructions: list[Instruction], target: int
) -> list[tuple[int, int]]:
    """Find all initial accumulator values that yield a target output.

    Propagates the target set backwards through each instruction as a union of
    disjoint closed integer intervals, merging adjacent intervals after every
    step.

    Args:
        instructions: Instructions in forward execution order.
        target: Desired final accumulator value.

    Returns:
        Sorted list of disjoint closed intervals containing all valid inputs.
    """
    intervals = [(target, target)]
    for instruction in reversed(instructions):
        intervals = merge_intervals(instruction.invert_intervals(intervals))
        if not intervals:
            break
    return intervals


def part_one(text: str) -> int | str:
    """Compute the location ID for item 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Final accumulator value starting from 2026.
    """
    return run_program(parse_program(text), initial_acc=2026)


def part_two(text: str) -> int | str:
    """Count all location IDs that produce item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Number of integer inputs that evaluate to 2026.
    """
    intervals = find_preimage_intervals(parse_program(text), target=2026)
    return sum(high - low + 1 for low, high in intervals)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
