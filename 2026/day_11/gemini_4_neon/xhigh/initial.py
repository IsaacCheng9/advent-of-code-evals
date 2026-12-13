"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

INITIAL_ITEM_NUMBER = 2026

_INSTRUCTION_RE = re.compile(
    r"^acc\s*=\s*(?:acc\s*\+\s*(?P<add>[+-]?\d+)|(?P<sub>[+-]?\d+)\s*-\s*acc)"
    r"(?:\s+if\s+acc\s*(?P<cmp>[<>])\s*(?P<bound>[+-]?\d+))?$"
)


@dataclass(frozen=True, slots=True)
class Instruction:
    """Single accumulator instruction with an optional comparison guard."""

    kind: Literal["add", "sub"]
    operand: int
    cmp_op: Literal["<", ">"] | None = None
    bound: int | None = None

    def apply(self, acc: int) -> int:
        """Apply this instruction to the accumulator value.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value after evaluating the optional condition.
        """
        if self.cmp_op == "<" and self.bound is not None and acc >= self.bound:
            return acc
        if self.cmp_op == ">" and self.bound is not None and acc <= self.bound:
            return acc

        if self.kind == "add":
            return acc + self.operand
        return self.operand - acc


def parse_program(text: str) -> list[Instruction]:
    """Parse warehouse logistics assembly instructions from raw input text.

    Args:
        text: Raw puzzle input containing one instruction per non-empty line.

    Returns:
        Ordered list of parsed instructions.

    Raises:
        ValueError: If a non-empty line does not match the instruction grammar.
    """
    instructions: list[Instruction] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue

        match = _INSTRUCTION_RE.fullmatch(line)
        if match is None:
            raise ValueError(f"Invalid instruction on line {line_no}: {line!r}")

        add_str = match.group("add")
        sub_str = match.group("sub")
        cmp_str = match.group("cmp")
        bound_str = match.group("bound")

        kind: Literal["add", "sub"]
        if add_str is not None:
            kind = "add"
            operand = int(add_str)
        else:
            kind = "sub"
            operand = int(sub_str)

        cmp_op: Literal["<", ">"] | None = None
        bound: int | None = None
        if cmp_str is not None:
            cmp_op = "<" if cmp_str == "<" else ">"
            bound = int(bound_str)

        instructions.append(
            Instruction(
                kind=kind,
                operand=operand,
                cmp_op=cmp_op,
                bound=bound,
            )
        )
    return instructions


def run_program(instructions: Iterable[Instruction], initial_acc: int) -> int:
    """Execute a sequence of instructions on an initial accumulator value.

    Args:
        instructions: Instructions to execute in order.
        initial_acc: Starting accumulator value.

    Returns:
        Final accumulator value after all instructions have run.
    """
    acc = initial_acc
    for instruction in instructions:
        acc = instruction.apply(acc)
    return acc


@dataclass(slots=True)
class _StepFunction:
    """Eventually-constant integer function stored by its discrete jumps.

    Represents f(x) = left_value + sum(d for p, d in deltas.items() if p <= x),
    where every stored delta is non-zero.
    """

    left_value: int
    deltas: dict[int, int]

    def evaluate(self, x: int) -> int:
        """Evaluate the step function at integer x."""
        return self.left_value + sum(
            delta for point, delta in self.deltas.items() if point <= x
        )

    def transform(
        self,
        kind: Literal["add", "sub"],
        operand: int,
    ) -> _StepFunction:
        """Push the multiplicity distribution through an unconditional op.

        Args:
            kind: Operation kind ("add" for x + operand, "sub" for
                operand - x).
            operand: Constant integer operand.

        Returns:
            Transformed step function over all integers.
        """
        if kind == "add":
            if operand == 0:
                return _StepFunction(self.left_value, dict(self.deltas))
            return _StepFunction(
                self.left_value,
                {point + operand: delta for point, delta in self.deltas.items()},
            )

        # For f'(y) = f(operand - y), the -infinity limit becomes the old
        # +infinity limit, and each jump at p becomes its negation at
        # y = operand + 1 - p.
        right_value = self.left_value + sum(self.deltas.values())
        return _StepFunction(
            right_value,
            {operand + 1 - point: -delta for point, delta in self.deltas.items()},
        )

    def split(self, threshold: int) -> tuple[_StepFunction, _StepFunction]:
        """Split the function into x < threshold and x >= threshold halves.

        Args:
            threshold: Integer boundary separating the two halves.

        Returns:
            Pair (below, at_or_above) whose pointwise sum equals self.
        """
        below_deltas: dict[int, int] = {}
        above_deltas: dict[int, int] = {}
        value_before = self.left_value
        delta_at_threshold = 0

        for point, delta in self.deltas.items():
            if point < threshold:
                below_deltas[point] = delta
                value_before += delta
            elif point > threshold:
                above_deltas[point] = delta
            else:
                delta_at_threshold = delta

        if value_before != 0:
            below_deltas[threshold] = -value_before

        value_at_threshold = value_before + delta_at_threshold
        if value_at_threshold != 0:
            above_deltas[threshold] = value_at_threshold

        return (
            _StepFunction(self.left_value, below_deltas),
            _StepFunction(0, above_deltas),
        )

    def add(self, other: _StepFunction) -> _StepFunction:
        """Return the pointwise sum of this step function and another."""
        merged = dict(self.deltas)
        for point, delta in other.deltas.items():
            updated = merged.get(point, 0) + delta
            if updated == 0:
                merged.pop(point, None)
            else:
                merged[point] = updated
        return _StepFunction(self.left_value + other.left_value, merged)


def count_preimages(instructions: Iterable[Instruction], target: int) -> int:
    """Count integer inputs that map to target after executing instructions.

    Tracks the forward multiplicity function w(y) = |{x in Z : P(x) = y}| as an
    eventually-constant step function. Each conditional instruction splits w at
    its guard threshold without duplicating existing breakpoints, adding at most
    two breakpoints per step for O(n^2) total time over n instructions.

    Args:
        instructions: Instructions to execute in order.
        target: Desired final accumulator value.

    Returns:
        Number of integer starting values that evaluate to target.
    """
    distribution = _StepFunction(left_value=1, deltas={})
    for instruction in instructions:
        if instruction.cmp_op is None or instruction.bound is None:
            distribution = distribution.transform(
                instruction.kind,
                instruction.operand,
            )
        elif instruction.cmp_op == "<":
            below, above = distribution.split(instruction.bound)
            distribution = below.transform(
                instruction.kind,
                instruction.operand,
            ).add(above)
        else:
            below, above = distribution.split(instruction.bound + 1)
            distribution = below.add(
                above.transform(instruction.kind, instruction.operand)
            )
    return distribution.evaluate(target)


def part_one(text: str) -> int | str:
    """Compute the location ID for item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Final accumulator value for item number 2026.
    """
    program = parse_program(text)
    return run_program(program, INITIAL_ITEM_NUMBER)


def part_two(text: str) -> int | str | None:
    """Count location IDs that produce item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Count of integer inputs whose final accumulator value is 2026.
    """
    program = parse_program(text)
    return count_preimages(program, INITIAL_ITEM_NUMBER)


def main() -> None:
    """Run the solution against the puzzle input file."""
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
