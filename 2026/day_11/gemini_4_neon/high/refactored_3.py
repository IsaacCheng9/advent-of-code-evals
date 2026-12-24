"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

TARGET_ITEM_ID = 2026


@dataclass(frozen=True, slots=True)
class Instruction:
    """Single warehouse logistics assembly instruction.

    Represents the affine update ``acc = sign * acc + offset`` where ``sign``
    is ``1`` for ``acc + offset`` and ``-1`` for ``offset - acc``, optionally
    guarded by ``acc < threshold`` or ``acc > threshold``.
    """

    sign: Literal[1, -1]
    offset: int
    cmp: Literal["<", ">"] | None = None
    threshold: int | None = None

    def apply(self, acc: int) -> int:
        """Apply this instruction to the accumulator and return the new value.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value after evaluating any guard condition.
        """
        if self.threshold is not None:
            if self.cmp == "<" and acc >= self.threshold:
                return acc
            if self.cmp == ">" and acc <= self.threshold:
                return acc
        return self.sign * acc + self.offset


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

        match tokens[:5]:
            case ["acc", "=", "acc", "+", operand_str]:
                sign: Literal[1, -1] = 1
            case ["acc", "=", operand_str, "-", "acc"]:
                sign = -1
            case _:
                raise ValueError(f"Invalid instruction: {raw_line.strip()!r}")

        match tokens[5:]:
            case []:
                cmp_op: Literal["<", ">"] | None = None
                threshold: int | None = None
            case ["if", "acc", "<", thresh_str]:
                cmp_op = "<"
                threshold = int(thresh_str)
            case ["if", "acc", ">", thresh_str]:
                cmp_op = ">"
                threshold = int(thresh_str)
            case _:
                raise ValueError(f"Invalid instruction: {raw_line.strip()!r}")

        instructions.append(Instruction(sign, int(operand_str), cmp_op, threshold))
    return instructions


def _split_step_function(
    base: int, jumps: dict[int, int], split: int
) -> tuple[int, dict[int, int], int, dict[int, int]]:
    """Split a piecewise-constant multiplicity function at ``split``.

    A multiplicity function ``m: Z -> Z`` is encoded by ``base = m(-inf)`` and
    a sparse map ``jumps`` of non-zero differences ``m(x) - m(x - 1)``. This
    decomposes ``m`` into a left part supported on ``(-inf, split)`` and a
    right part supported on ``[split, +inf)``.

    Args:
        base: Constant value of ``m(x)`` as ``x -> -inf``.
        jumps: Mapping from breakpoint ``x`` to non-zero jump ``m(x)-m(x-1)``.
        split: First integer belonging to the right half-line.

    Returns:
        Tuple ``(left_base, left_jumps, right_base, right_jumps)``.
    """
    left_jumps: dict[int, int] = {}
    right_jumps: dict[int, int] = {}
    val_before = base
    val_at = base

    for pos, delta in jumps.items():
        if pos < split:
            left_jumps[pos] = delta
            val_before += delta
            val_at += delta
        elif pos == split:
            val_at += delta
        else:
            right_jumps[pos] = delta

    if val_before:
        left_jumps[split] = -val_before
    if val_at:
        right_jumps[split] = val_at
    return base, left_jumps, 0, right_jumps


def _transform_step_function(
    base: int,
    jumps: dict[int, int],
    sign: Literal[1, -1],
    offset: int,
) -> tuple[int, dict[int, int]]:
    """Push a step function forward through ``x -> sign * x + offset``.

    Args:
        base: Constant value of ``m(x)`` as ``x -> -inf``.
        jumps: Sparse map of non-zero step jumps.
        sign: ``1`` for translation, ``-1`` for reflection.
        offset: Additive constant of the affine map.

    Returns:
        Transformed ``(base, jumps)`` pair.
    """
    if sign == 1:
        return base, {pos + offset: delta for pos, delta in jumps.items()}

    # Reflecting x -> offset - x swaps -inf and +inf, and maps a jump from
    # (pos - 1) to pos into a reversed jump at (offset + 1 - pos).
    reflected_base = base + sum(jumps.values())
    pivot = offset + 1
    return reflected_base, {pivot - pos: -delta for pos, delta in jumps.items()}


def _merge_jumps(first: dict[int, int], second: dict[int, int]) -> dict[int, int]:
    """Sum two sparse jump tables, dropping positions that cancel to zero.

    Args:
        first: First jump table (may be mutated if larger).
        second: Second jump table (may be mutated if larger).

    Returns:
        Merged jump table containing only non-zero entries.
    """
    if len(first) < len(second):
        first, second = second, first
    for pos, delta in second.items():
        updated = first.get(pos, 0) + delta
        if updated:
            first[pos] = updated
        else:
            first.pop(pos, None)
    return first


def part_one(text: str) -> int:
    """Compute the location ID for item number 2026.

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

    Propagates the exact multiplicity function ``m(x)`` forward from the
    constant function ``m(x) = 1`` across all integers. Each conditional
    instruction partitions existing breakpoints without duplicating them and
    introduces at most two new breakpoints, bounding the jump table size to
    ``O(N)`` and total runtime to ``O(N^2)`` in the program length ``N``.

    Args:
        text: Raw puzzle input text.

    Returns:
        Number of integer inputs whose program output equals 2026.
    """
    base = 1
    jumps: dict[int, int] = {}

    for instr in parse_program(text):
        if instr.cmp is None or instr.threshold is None:
            base, jumps = _transform_step_function(
                base, jumps, instr.sign, instr.offset
            )
            continue

        split = instr.threshold if instr.cmp == "<" else instr.threshold + 1
        left_base, left_jumps, right_base, right_jumps = _split_step_function(
            base, jumps, split
        )
        if instr.cmp == "<":
            left_base, left_jumps = _transform_step_function(
                left_base, left_jumps, instr.sign, instr.offset
            )
        else:
            right_base, right_jumps = _transform_step_function(
                right_base, right_jumps, instr.sign, instr.offset
            )

        base = left_base + right_base
        jumps = _merge_jumps(left_jumps, right_jumps)

    return base + sum(delta for pos, delta in jumps.items() if pos <= TARGET_ITEM_ID)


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
