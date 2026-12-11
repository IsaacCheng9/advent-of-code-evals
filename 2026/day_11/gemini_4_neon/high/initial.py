"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

INSTRUCTION_RE = re.compile(
    r"^acc = (?:acc \+ (?P<add>-?\d+)|(?P<sub>-?\d+) - acc)"
    r"(?: if acc (?P<cmp>[<>]) (?P<threshold>-?\d+))?$"
)

START_ITEM_ID = 2026


@dataclass(frozen=True, slots=True)
class Instruction:
    """Single warehouse logistics assembly instruction."""

    op: Literal["add", "sub"]
    operand: int
    cmp: Literal["<", ">"] | None = None
    threshold: int | None = None

    def apply(self, acc: int) -> int:
        """Apply this instruction to the accumulator and return the new value.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value after evaluating any guard condition.
        """
        if (
            self.cmp == "<"
            and self.threshold is not None
            and not (acc < self.threshold)
        ):
            return acc
        if (
            self.cmp == ">"
            and self.threshold is not None
            and not (acc > self.threshold)
        ):
            return acc

        if self.op == "add":
            return acc + self.operand
        return self.operand - acc

    def preimage(self, intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
        """Compute the exact sorted disjoint preimage of closed intervals.

        Maps a sorted list of non-adjacent closed integer intervals [lo, hi]
        of output values to the sorted list of non-adjacent closed integer
        intervals of input values that produce them under this instruction.

        Args:
            intervals: Sorted, disjoint, non-adjacent closed output intervals.

        Returns:
            Sorted, disjoint, non-adjacent closed input intervals.
        """
        operand = self.operand
        if self.cmp is None or self.threshold is None:
            if self.op == "add":
                return [(lo - operand, hi - operand) for lo, hi in intervals]
            return [(operand - hi, operand - lo) for lo, hi in reversed(intervals)]

        threshold = self.threshold
        lower: list[tuple[int, int]] = []
        upper: list[tuple[int, int]] = []

        if self.cmp == "<":
            # Taken inputs satisfy x <= threshold - 1; untaken satisfy
            # x >= threshold. The two half-lines are separated at threshold.
            upper_bound = threshold - 1
            if self.op == "add":
                for lo, hi in intervals:
                    nlo = lo - operand
                    nhi = hi - operand
                    if nlo <= upper_bound:
                        lower.append((nlo, min(nhi, upper_bound)))
            else:
                for lo, hi in reversed(intervals):
                    nlo = operand - hi
                    nhi = operand - lo
                    if nlo <= upper_bound:
                        lower.append((nlo, min(nhi, upper_bound)))

            for lo, hi in intervals:
                if hi >= threshold:
                    upper.append((max(lo, threshold), hi))
        else:
            # Untaken inputs satisfy x <= threshold; taken satisfy
            # x >= threshold + 1.
            for lo, hi in intervals:
                if lo <= threshold:
                    lower.append((lo, min(hi, threshold)))

            lower_bound = threshold + 1
            if self.op == "add":
                for lo, hi in intervals:
                    nlo = lo - operand
                    nhi = hi - operand
                    if nhi >= lower_bound:
                        upper.append((max(nlo, lower_bound), nhi))
            else:
                for lo, hi in reversed(intervals):
                    nlo = operand - hi
                    nhi = operand - lo
                    if nhi >= lower_bound:
                        upper.append((max(nlo, lower_bound), nhi))

        # Both halves remain sorted and internally non-adjacent because each
        # branch is an isometry, so only the seam at threshold can merge.
        if lower and upper and lower[-1][1] + 1 == upper[0][0]:
            lower[-1] = (lower[-1][0], upper[0][1])
            lower.extend(upper[1:])
            return lower
        lower.extend(upper)
        return lower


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

        add_val = match.group("add")
        sub_val = match.group("sub")
        cmp_op = match.group("cmp")
        threshold_val = match.group("threshold")

        if add_val is not None:
            op: Literal["add", "sub"] = "add"
            operand = int(add_val)
        else:
            op = "sub"
            operand = int(sub_val)

        if cmp_op == "<":
            cmp_lit: Literal["<", ">"] | None = "<"
            threshold: int | None = int(threshold_val)
        elif cmp_op == ">":
            cmp_lit = ">"
            threshold = int(threshold_val)
        else:
            cmp_lit = None
            threshold = None

        instructions.append(Instruction(op, operand, cmp_lit, threshold))
    return instructions


def run_program(instructions: list[Instruction], start: int) -> int:
    """Execute instructions sequentially from a starting accumulator value.

    Args:
        instructions: Ordered list of instructions to run.
        start: Initial accumulator value.

    Returns:
        Final accumulator value after all instructions finish.
    """
    acc = start
    for instr in instructions:
        acc = instr.apply(acc)
    return acc


def part_one(text: str) -> int | str:
    """Compute the location ID for item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Final accumulator value after running the program on 2026.
    """
    instructions = parse_program(text)
    return run_program(instructions, START_ITEM_ID)


def part_two(text: str) -> int | str:
    """Count all integer location IDs that produce item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Number of integer inputs whose program output equals 2026.
    """
    instructions = parse_program(text)
    intervals: list[tuple[int, int]] = [(START_ITEM_ID, START_ITEM_ID)]
    for instr in reversed(instructions):
        intervals = instr.preimage(intervals)
    return sum(hi - lo + 1 for lo, hi in intervals)


def main() -> None:
    """Run the solution on the puzzle input file."""
    input_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[2] / "input.txt"
    )
    text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(text)}")
    p2 = part_two(text)
    if p2 is not None:
        print(f"Part 2: {p2}")


if __name__ == "__main__":
    main()
