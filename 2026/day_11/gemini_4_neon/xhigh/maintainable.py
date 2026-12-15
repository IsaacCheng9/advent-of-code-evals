"""Advent of Code 2026 Day 11: Sprawling Warehouse.

Executes the warehouse accumulator assembly forward for Part 1, and tracks the
integer multiplicity distribution as a sparse step function for Part 2.
"""

import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum, StrEnum, auto
from pathlib import Path

PI_ITEM_NUMBER = 2026

_INSTRUCTION_RE = re.compile(
    r"""
    ^
    acc \s* = \s*
    (?:
        acc \s* \+ \s* (?P<add>[+-]?\d+)
        | (?P<sub_from>[+-]?\d+) \s* - \s* acc
    )
    (?:
        \s+ if \s+ acc \s* (?P<cmp>[<>]) \s* (?P<bound>[+-]?\d+)
    )?
    $
    """,
    re.VERBOSE,
)


class Operation(Enum):
    """Arithmetic operation applied to the accumulator."""

    ADD = auto()
    SUBTRACT_FROM = auto()


class Comparator(StrEnum):
    """Strict inequality operator for an instruction guard."""

    LT = "<"
    GT = ">"


@dataclass(frozen=True, slots=True)
class Guard:
    """Conditional predicate determining whether an instruction runs."""

    comparator: Comparator
    bound: int

    def matches(self, acc: int) -> bool:
        """Return whether the accumulator satisfies this guard.

        Args:
            acc: Current accumulator value.

        Returns:
            True if the guard condition holds for acc, False otherwise.
        """
        match self.comparator:
            case Comparator.LT:
                return acc < self.bound
            case Comparator.GT:
                return acc > self.bound


@dataclass(frozen=True, slots=True)
class Instruction:
    """Single accumulator instruction with an optional guard condition."""

    op: Operation
    operand: int
    guard: Guard | None = None

    def apply(self, acc: int) -> int:
        """Apply this instruction to an accumulator value.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value, unchanged if the guard does not match.
        """
        if self.guard is not None and not self.guard.matches(acc):
            return acc

        match self.op:
            case Operation.ADD:
                return acc + self.operand
            case Operation.SUBTRACT_FROM:
                return self.operand - acc


def _parse_instruction(line: str, line_no: int) -> Instruction:
    """Parse one stripped instruction line into an Instruction."""
    match = _INSTRUCTION_RE.fullmatch(line)
    if match is None:
        raise ValueError(f"Invalid instruction on line {line_no}: {line!r}")

    add_str = match.group("add")
    if add_str is not None:
        op = Operation.ADD
        operand = int(add_str)
    else:
        op = Operation.SUBTRACT_FROM
        operand = int(match.group("sub_from"))

    cmp_str = match.group("cmp")
    guard = (
        Guard(comparator=Comparator(cmp_str), bound=int(match.group("bound")))
        if cmp_str is not None
        else None
    )
    return Instruction(op=op, operand=operand, guard=guard)


def parse_program(text: str) -> list[Instruction]:
    """Parse warehouse logistics assembly instructions from raw input text.

    Args:
        text: Raw puzzle input containing one instruction per non-empty line.

    Returns:
        Ordered list of parsed instructions.

    Raises:
        ValueError: If a non-empty line does not match the instruction grammar.
    """
    return [
        _parse_instruction(line, line_no)
        for line_no, raw_line in enumerate(text.splitlines(), start=1)
        if (line := raw_line.strip())
    ]


def run_program(instructions: Iterable[Instruction], initial_acc: int) -> int:
    """Execute a sequence of instructions from an initial accumulator value.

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


@dataclass(frozen=True, slots=True)
class StepFunction:
    """Eventually-constant integer function stored by its jump points.

    Represents f: Z -> Z via its limit as x -> -infinity (``left_value``) and
    a sparse map of non-zero jumps ``jumps[p] = f(p) - f(p - 1)``:

        f(x) = left_value + sum(delta for p, delta in jumps.items() if p <= x)
    """

    left_value: int
    jumps: dict[int, int]

    @classmethod
    def constant(cls, value: int) -> StepFunction:
        """Create a step function equal to value at every integer.

        Args:
            value: Constant output value across all integers.

        Returns:
            Constant step function with no jump points.
        """
        return cls(left_value=value, jumps={})

    def evaluate(self, x: int) -> int:
        """Evaluate the step function at integer x.

        Args:
            x: Integer input point.

        Returns:
            Function value f(x).
        """
        return self.left_value + sum(
            delta for point, delta in self.jumps.items() if point <= x
        )

    def shift(self, offset: int) -> StepFunction:
        """Shift the function forward through x -> x + offset.

        Computes f'(y) = f(y - offset), keeping the -infinity limit and
        translating every jump point p to p + offset.

        Args:
            offset: Constant integer added to each input.

        Returns:
            Shifted step function.
        """
        if offset == 0:
            return self
        return StepFunction(
            left_value=self.left_value,
            jumps={point + offset: delta for point, delta in self.jumps.items()},
        )

    def reflect(self, constant: int) -> StepFunction:
        """Reflect the function through x -> constant - x.

        Computes f'(y) = f(constant - y). The new -infinity limit equals the
        old +infinity limit, and each jump delta = f(p) - f(p - 1) becomes
        -delta at y = constant + 1 - p, since constant - y = p - 1 while
        constant - (y - 1) = p.

        Args:
            constant: Constant integer in ``constant - x``.

        Returns:
            Reflected step function.
        """
        right_value = self.left_value + sum(self.jumps.values())
        return StepFunction(
            left_value=right_value,
            jumps={constant + 1 - point: -delta for point, delta in self.jumps.items()},
        )

    def split(self, threshold: int) -> tuple[StepFunction, StepFunction]:
        """Partition the function into x < threshold and x >= threshold halves.

        Args:
            threshold: Integer boundary separating the two halves.

        Returns:
            Pair ``(below, at_or_above)`` that vanishes on the complementary
            half-line and satisfies ``below + at_or_above == self``.
        """
        below_jumps: dict[int, int] = {}
        above_jumps: dict[int, int] = {}
        value_before = self.left_value
        jump_at_threshold = 0

        for point, delta in self.jumps.items():
            if point < threshold:
                below_jumps[point] = delta
                value_before += delta
            elif point > threshold:
                above_jumps[point] = delta
            else:
                jump_at_threshold = delta

        # Drop the lower half from f(threshold - 1) to 0 at threshold.
        if value_before != 0:
            below_jumps[threshold] = -value_before

        # Raise the upper half from 0 to f(threshold) at threshold.
        value_at_threshold = value_before + jump_at_threshold
        if value_at_threshold != 0:
            above_jumps[threshold] = value_at_threshold

        return (
            StepFunction(left_value=self.left_value, jumps=below_jumps),
            StepFunction(left_value=0, jumps=above_jumps),
        )

    def __add__(self, other: StepFunction) -> StepFunction:
        """Return the pointwise sum of this step function and another.

        Args:
            other: Step function to add pointwise.

        Returns:
            Combined step function with zero-sum jumps pruned.
        """
        merged = dict(self.jumps)
        for point, delta in other.jumps.items():
            updated = merged.get(point, 0) + delta
            if updated == 0:
                merged.pop(point, None)
            else:
                merged[point] = updated
        return StepFunction(
            left_value=self.left_value + other.left_value,
            jumps=merged,
        )


def _apply_operation(
    distribution: StepFunction,
    op: Operation,
    operand: int,
) -> StepFunction:
    """Push a distribution through an unconditional arithmetic operation."""
    match op:
        case Operation.ADD:
            return distribution.shift(operand)
        case Operation.SUBTRACT_FROM:
            return distribution.reflect(operand)


def _apply_instruction(
    distribution: StepFunction,
    instruction: Instruction,
) -> StepFunction:
    """Push a multiplicity distribution forward through one instruction."""
    if instruction.guard is None:
        return _apply_operation(
            distribution,
            instruction.op,
            instruction.operand,
        )

    match instruction.guard.comparator:
        case Comparator.LT:
            active, inactive = distribution.split(instruction.guard.bound)
        case Comparator.GT:
            # Treat acc > bound as acc >= bound + 1 on integer inputs.
            inactive, active = distribution.split(instruction.guard.bound + 1)

    return _apply_operation(active, instruction.op, instruction.operand) + inactive


def count_preimages(instructions: Iterable[Instruction], target: int) -> int:
    """Count integer inputs that map to target after executing instructions.

    Tracks the forward multiplicity function w(y) = |{x in Z : P(x) = y}| as an
    eventually-constant step function starting at w(y) = 1. Each conditional
    instruction partitions existing jumps without duplicating them, adding at
    most two jumps per step for O(n^2) total time and O(n) space over n
    instructions.

    Args:
        instructions: Instructions to execute in order.
        target: Desired final accumulator value.

    Returns:
        Number of integer starting values that evaluate to target.
    """
    distribution = StepFunction.constant(1)
    for instruction in instructions:
        distribution = _apply_instruction(distribution, instruction)
    return distribution.evaluate(target)


def part_one(text: str) -> int:
    """Compute the location ID for item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Final accumulator value for item number 2026.
    """
    program = parse_program(text)
    return run_program(program, PI_ITEM_NUMBER)


def part_two(text: str) -> int:
    """Count location IDs that produce item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Count of integer inputs whose final accumulator value is 2026.
    """
    program = parse_program(text)
    return count_preimages(program, PI_ITEM_NUMBER)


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
