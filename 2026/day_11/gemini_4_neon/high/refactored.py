"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

TARGET_ITEM_ID = 2026

type Op = Literal["add", "sub"]
type Cmp = Literal["<", ">"]


@dataclass(frozen=True, slots=True)
class Instruction:
    """Single warehouse logistics assembly instruction."""

    op: Op
    operand: int
    cmp: Cmp | None = None
    threshold: int | None = None

    def apply(self, acc: int) -> int:
        """Apply this instruction to an accumulator value.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value after evaluating any guard condition.
        """
        if self.threshold is not None:
            if self.cmp == "<" and not (acc < self.threshold):
                return acc
            if self.cmp == ">" and not (acc > self.threshold):
                return acc
        return acc + self.operand if self.op == "add" else self.operand - acc


@dataclass(slots=True)
class MultiplicityMap:
    """Piecewise-constant input multiplicity function over all integers.

    Represents m(x), the number of initial location IDs reaching accumulator
    value x, via its end limits and discrete derivative (jump points):

        m(x) = neg_inf + sum(d for pos, d in jumps.items() if pos <= x)

    Only nonzero jumps are stored. Each conditional instruction splits the
    line once and introduces at most two jumps, keeping the representation
    O(N) in size and O(N^2) total time over N instructions.
    """

    neg_inf: int = 1
    pos_inf: int = 1
    jumps: dict[int, int] = field(default_factory=dict)

    def count_at(self, value: int) -> int:
        """Return the number of initial inputs that map to value.

        Args:
            value: Target accumulator value.

        Returns:
            Input multiplicity m(value).
        """
        return self.neg_inf + sum(
            delta for pos, delta in self.jumps.items() if pos <= value
        )

    def apply(self, instr: Instruction) -> None:
        """Push the multiplicity map forward through one instruction.

        Under a reflection y = c - x, m'(y) = m(c - y), so
        m'(y) - m'(y - 1) = -(m(c - y + 1) - m(c - y)). Thus each jump
        (pos, delta) moves to (c + 1 - pos, -delta) and the -inf/+inf limits
        swap.

        Args:
            instr: Logistics instruction to apply.
        """
        operand = instr.operand
        if instr.cmp is None or instr.threshold is None:
            if instr.op == "add":
                self.jumps = {pos + operand: delta for pos, delta in self.jumps.items()}
            else:
                self.neg_inf, self.pos_inf = self.pos_inf, self.neg_inf
                pivot = operand + 1
                self.jumps = {pivot - pos: -delta for pos, delta in self.jumps.items()}
            return

        # Partition m into left (x < split) and right (x >= split).
        split = instr.threshold if instr.cmp == "<" else instr.threshold + 1
        left_jumps: dict[int, int] = {}
        right_jumps: dict[int, int] = {}
        val_before = self.neg_inf
        at_split = 0

        for pos, delta in self.jumps.items():
            if pos < split:
                left_jumps[pos] = delta
                val_before += delta
            elif pos > split:
                right_jumps[pos] = delta
            else:
                at_split = delta

        if val_before:
            left_jumps[split] = -val_before
        val_at = val_before + at_split
        if val_at:
            right_jumps[split] = val_at

        if instr.cmp == "<":
            taken_jumps, untaken_jumps = left_jumps, right_jumps
            taken_neg, taken_pos = self.neg_inf, 0
            untaken_neg, untaken_pos = 0, self.pos_inf
        else:
            taken_jumps, untaken_jumps = right_jumps, left_jumps
            taken_neg, taken_pos = 0, self.pos_inf
            untaken_neg, untaken_pos = self.neg_inf, 0

        # Transform the taken branch and sum it with the untaken branch.
        if instr.op == "add":
            self.neg_inf = untaken_neg + taken_neg
            self.pos_inf = untaken_pos + taken_pos
            for pos, delta in taken_jumps.items():
                new_pos = pos + operand
                new_delta = untaken_jumps.get(new_pos, 0) + delta
                if new_delta:
                    untaken_jumps[new_pos] = new_delta
                else:
                    untaken_jumps.pop(new_pos, None)
        else:
            self.neg_inf = untaken_neg + taken_pos
            self.pos_inf = untaken_pos + taken_neg
            pivot = operand + 1
            for pos, delta in taken_jumps.items():
                new_pos = pivot - pos
                new_delta = untaken_jumps.get(new_pos, 0) - delta
                if new_delta:
                    untaken_jumps[new_pos] = new_delta
                else:
                    untaken_jumps.pop(new_pos, None)

        self.jumps = untaken_jumps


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
        tokens = raw_line.split()
        if not tokens:
            continue

        match tokens:
            case ["acc", "=", "acc", "+", val]:
                instructions.append(Instruction("add", int(val)))
            case ["acc", "=", val, "-", "acc"]:
                instructions.append(Instruction("sub", int(val)))
            case [
                "acc",
                "=",
                "acc",
                "+",
                val,
                "if",
                "acc",
                "<" | ">" as cmp,
                thr,
            ]:
                instructions.append(Instruction("add", int(val), cmp, int(thr)))
            case [
                "acc",
                "=",
                val,
                "-",
                "acc",
                "if",
                "acc",
                "<" | ">" as cmp,
                thr,
            ]:
                instructions.append(Instruction("sub", int(val), cmp, int(thr)))
            case _:
                raise ValueError(f"Invalid instruction: {raw_line.strip()!r}")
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

    Args:
        text: Raw puzzle input text.

    Returns:
        Number of integer inputs whose program output equals 2026.
    """
    multiplicities = MultiplicityMap()
    for instr in parse_program(text):
        multiplicities.apply(instr)
    return multiplicities.count_at(TARGET_ITEM_ID)


def main() -> None:
    """Run both parts on the puzzle input file."""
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
