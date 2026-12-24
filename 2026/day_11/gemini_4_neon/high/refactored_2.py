"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

type Op = Literal["add", "sub"]
type Cmp = Literal["<", ">"]
type Guard = tuple[Cmp, int]

INSTRUCTION_RE = re.compile(
    r"^acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<cmp>[<>]) (?P<threshold>-?\d+))?$"
)

TARGET_ITEM_ID = 2026


@dataclass(frozen=True, slots=True)
class StepFunction:
    """Piecewise-constant integer function stored by sparse first differences.

    Represents f(x) = base + sum(d for p, d in deltas.items() if p <= x),
    where base is the limit as x approaches -infinity and deltas maps each
    breakpoint p to its nonzero jump f(p) - f(p - 1).
    """

    base: int
    deltas: dict[int, int]

    def shift(self, offset: int) -> StepFunction:
        """Return the pushforward g(y) = f(y - offset) under x -> x + offset.

        Args:
            offset: Additive shift applied to the domain.

        Returns:
            Shifted step function.
        """
        if offset == 0:
            return self
        return StepFunction(
            self.base,
            {point + offset: delta for point, delta in self.deltas.items()},
        )

    def reflect(self, origin: int) -> StepFunction:
        """Return the pushforward g(y) = f(origin - y) under x -> origin - x.

        Args:
            origin: Reflection constant in the subtraction expression.

        Returns:
            Reflected step function.
        """
        # As y -> -infinity, origin - y -> +infinity, so g(-inf) = f(+inf).
        # The jump at y is f(origin - y) - f(origin - y + 1), which equals
        # -delta(origin + 1 - y) and places -delta at y = origin + 1 - point.
        new_base = self.base + sum(self.deltas.values())
        return StepFunction(
            new_base,
            {origin + 1 - point: -delta for point, delta in self.deltas.items()},
        )

    def split(self, cut: int) -> tuple[StepFunction, StepFunction]:
        """Partition f into its restrictions on x < cut and x >= cut.

        Args:
            cut: Exclusive upper bound for the left piece and inclusive lower
                bound for the right piece.

        Returns:
            Tuple (left, right) with left(x) = f(x) for x < cut (else 0) and
            right(x) = f(x) for x >= cut (else 0).
        """
        left_deltas: dict[int, int] = {}
        right_deltas: dict[int, int] = {}
        val_before_cut = self.base

        for point, delta in self.deltas.items():
            if point < cut:
                left_deltas[point] = delta
                val_before_cut += delta
            else:
                right_deltas[point] = delta

        # Drop the left piece to 0 at cut and raise the right piece from 0.
        if val_before_cut:
            left_deltas[cut] = -val_before_cut
            new_cut_delta = right_deltas.get(cut, 0) + val_before_cut
            if new_cut_delta:
                right_deltas[cut] = new_cut_delta
            else:
                right_deltas.pop(cut, None)

        return StepFunction(self.base, left_deltas), StepFunction(0, right_deltas)

    def __add__(self, other: StepFunction) -> StepFunction:
        """Return the pointwise sum of two step functions.

        Args:
            other: Step function to add.

        Returns:
            Sum step function with zero-valued deltas pruned.
        """
        merged = dict(self.deltas)
        for point, delta in other.deltas.items():
            new_delta = merged.get(point, 0) + delta
            if new_delta:
                merged[point] = new_delta
            else:
                merged.pop(point, None)
        return StepFunction(self.base + other.base, merged)

    def evaluate(self, x: int) -> int:
        """Evaluate the step function at integer point x.

        Args:
            x: Integer coordinate to query.

        Returns:
            Value f(x).
        """
        return self.base + sum(
            delta for point, delta in self.deltas.items() if point <= x
        )


@dataclass(frozen=True, slots=True)
class Instruction:
    """Single warehouse logistics assembly instruction."""

    op: Op
    operand: int
    guard: Guard | None = None

    def apply(self, acc: int) -> int:
        """Apply this instruction to a single accumulator value.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value after evaluating any guard condition.
        """
        if self.guard is not None:
            cmp_op, threshold = self.guard
            if (cmp_op == "<" and acc >= threshold) or (
                cmp_op == ">" and acc <= threshold
            ):
                return acc

        if self.op == "add":
            return acc + self.operand
        return self.operand - acc

    def push_forward(self, counts: StepFunction) -> StepFunction:
        """Push an input-multiplicity function through this instruction.

        Args:
            counts: Function mapping each accumulator value before this
                instruction to the number of initial inputs reaching it.

        Returns:
            Multiplicity function after executing this instruction.
        """
        if self.guard is None:
            return self._transform(counts)

        cmp_op, threshold = self.guard
        if cmp_op == "<":
            taken, untaken = counts.split(threshold)
        else:
            untaken, taken = counts.split(threshold + 1)
        return untaken + self._transform(taken)

    def _transform(self, counts: StepFunction) -> StepFunction:
        """Apply this instruction's unconditional op to a step function."""
        if self.op == "add":
            return counts.shift(self.operand)
        return counts.reflect(self.operand)


def parse_program(text: str) -> list[Instruction]:
    """Parse puzzle input text into a sequence of instructions.

    Args:
        text: Raw multiline logistics program text.

    Returns:
        Ordered list of parsed instructions.

    Raises:
        ValueError: If any non-empty line does not match the assembly grammar.
    """
    instructions: list[Instruction] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = INSTRUCTION_RE.match(line)
        if match is None:
            raise ValueError(f"Invalid instruction: {line!r}")

        if (add_val := match.group("add")) is not None:
            op: Op = "add"
            operand = int(add_val)
        else:
            op = "sub"
            operand = int(match.group("sub"))

        cmp_op = match.group("cmp")
        guard: Guard | None = None
        if cmp_op == "<":
            guard = ("<", int(match.group("threshold")))
        elif cmp_op == ">":
            guard = (">", int(match.group("threshold")))

        instructions.append(Instruction(op, operand, guard))
    return instructions


def part_one(text: str) -> int:
    """Compute the location ID reported for item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Final accumulator value after running the program on 2026.
    """
    acc = TARGET_ITEM_ID
    for instr in parse_program(text):
        acc = instr.apply(acc)
    return acc


def part_two(text: str) -> int:
    """Count all integer location IDs that produce item number 2026.

    Starts from the uniform multiplicity function m(x) = 1 over all integers
    and pushes it forward through each instruction so folds collapse onto a
    small number of breakpoints instead of expanding exponentially backwards.

    Args:
        text: Raw puzzle input text.

    Returns:
        Number of integer inputs whose program output equals 2026.
    """
    counts = StepFunction(base=1, deltas={})
    for instr in parse_program(text):
        counts = instr.push_forward(counts)
    return counts.evaluate(TARGET_ITEM_ID)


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
