"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import sys
from bisect import bisect_left, bisect_right
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, NamedTuple

PI_ITEM_NUMBER = 2026

type Op = Literal["add", "sub"]
type CmpOp = Literal["<", ">"]
type Guard = tuple[CmpOp, int]
type _JumpTable = tuple[int, list[int], list[int]]


class Instruction(NamedTuple):
    """Single accumulator instruction with an optional comparison guard."""

    kind: Op
    operand: int
    guard: Guard | None = None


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
    append = instructions.append

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        parts = raw_line.split()
        if not parts:
            continue

        try:
            match parts:
                case ["acc", "=", "acc", "+", val, *rest]:
                    kind: Op = "add"
                case ["acc", "=", val, "-", "acc", *rest]:
                    kind = "sub"
                case _:
                    raise ValueError

            match rest:
                case []:
                    guard: Guard | None = None
                case ["if", "acc", ("<" | ">") as cmp_op, bound]:
                    guard = (cmp_op, int(bound))
                case _:
                    raise ValueError

            append(Instruction(kind, int(val), guard))
        except ValueError as exc:
            msg = f"Invalid instruction on line {line_no}: {raw_line.strip()!r}"
            raise ValueError(msg) from exc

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
    for kind, operand, guard in instructions:
        if guard is not None:
            cmp_op, bound = guard
            if (cmp_op == "<" and acc >= bound) or (cmp_op == ">" and acc <= bound):
                continue
        acc = acc + operand if kind == "add" else operand - acc
    return acc


def _merge_deltas(
    points_a: list[int],
    deltas_a: list[int],
    points_b: list[int],
    deltas_b: list[int],
) -> tuple[list[int], list[int]]:
    """Merge two sorted jump tables, summing equal points and dropping zeros.

    Uses disjoint fast paths and slices outside the overlapping coordinate
    window so only overlapping breakpoints enter the merge loop.

    Args:
        points_a: Strictly increasing jump coordinates for the first table.
        deltas_a: Non-zero jump sizes matching points_a.
        points_b: Strictly increasing jump coordinates for the second table.
        deltas_b: Non-zero jump sizes matching points_b.

    Returns:
        Merged strictly increasing points and non-zero deltas.
    """
    if not points_a:
        return points_b, deltas_b
    if not points_b:
        return points_a, deltas_a
    if points_a[-1] < points_b[0]:
        return points_a + points_b, deltas_a + deltas_b
    if points_b[-1] < points_a[0]:
        return points_b + points_a, deltas_b + deltas_a

    # Keep the table with the smaller minimum coordinate first so its prefix
    # before points_b[0] can be copied in a single slice.
    if points_b[0] < points_a[0]:
        points_a, deltas_a, points_b, deltas_b = (
            points_b,
            deltas_b,
            points_a,
            deltas_a,
        )

    i = bisect_left(points_a, points_b[0])
    j = 0
    len_a = len(points_a)
    len_b = len(points_b)

    out_points = points_a[:i]
    out_deltas = deltas_a[:i]
    append_point = out_points.append
    append_delta = out_deltas.append

    while i < len_a and j < len_b:
        xa = points_a[i]
        xb = points_b[j]
        if xa < xb:
            append_point(xa)
            append_delta(deltas_a[i])
            i += 1
        elif xb < xa:
            append_point(xb)
            append_delta(deltas_b[j])
            j += 1
        else:
            if combined := deltas_a[i] + deltas_b[j]:
                append_point(xa)
                append_delta(combined)
            i += 1
            j += 1

    if i < len_a:
        out_points.extend(points_a[i:])
        out_deltas.extend(deltas_a[i:])
    elif j < len_b:
        out_points.extend(points_b[j:])
        out_deltas.extend(deltas_b[j:])

    return out_points, out_deltas


@dataclass(slots=True)
class _StepFunction:
    """Eventually-constant integer multiplicity distribution.

    Stores a sorted jump table g(u) = left_value + sum(d for p <= u) under a
    lazy affine coordinate frame y = sign * u + offset (sign in {-1, 1}), so
    that w(y) = g(sign * (y - offset)). Unconditional instructions update only
    (sign, offset) in O(1) time.
    """

    left_value: int = 1
    points: list[int] = field(default_factory=list)
    deltas: list[int] = field(default_factory=list)
    sign: Literal[-1, 1] = 1
    offset: int = 0

    def apply_unconditional(self, kind: Op, operand: int) -> None:
        """Push the distribution through an unconditional operation in O(1)."""
        if kind == "sub":
            self.sign = -1 if self.sign == 1 else 1
            self.offset = operand - self.offset
        else:
            self.offset += operand

    def _split(self, threshold: int) -> tuple[_JumpTable, _JumpTable]:
        """Split g(u) into u < threshold and u >= threshold halves."""
        points = self.points
        deltas = self.deltas
        idx = bisect_left(points, threshold)
        value_before = self.left_value + sum(deltas[:idx])

        below_points = points[:idx]
        below_deltas = deltas[:idx]
        if value_before:
            below_points.append(threshold)
            below_deltas.append(-value_before)

        if idx < len(points) and points[idx] == threshold:
            value_at = value_before + deltas[idx]
            if value_at:
                above_points = points[idx:]
                above_deltas = [value_at, *deltas[idx + 1 :]]
            else:
                above_points = points[idx + 1 :]
                above_deltas = deltas[idx + 1 :]
        elif value_before:
            above_points = [threshold, *points[idx:]]
            above_deltas = [value_before, *deltas[idx:]]
        else:
            above_points = points[idx:]
            above_deltas = deltas[idx:]

        return (
            (self.left_value, below_points, below_deltas),
            (0, above_points, above_deltas),
        )

    def apply_conditional(
        self,
        kind: Op,
        operand: int,
        cmp_op: CmpOp,
        bound: int,
    ) -> None:
        """Push the distribution through a guarded instruction."""
        if kind == "add" and operand == 0:
            return

        # Convert the guard in y-space to a half-line threshold in u-space.
        y_below = cmp_op == "<"
        y_threshold = bound if y_below else bound + 1
        if self.sign == 1:
            active_below = y_below
            threshold = y_threshold - self.offset
        else:
            active_below = not y_below
            threshold = self.offset - y_threshold + 1

        below, above = self._split(threshold)
        if active_below:
            moved, kept = below, above
        else:
            moved, kept = above, below

        # Absorb the op into the affine frame when the inactive half is
        # smaller, then apply its inverse to that smaller half instead.
        flip_frame = len(moved[1]) > len(kept[1])
        if flip_frame:
            moved, kept = kept, moved

        moved_left, moved_points, moved_deltas = moved
        kept_left, kept_points, kept_deltas = kept

        if kind == "sub":
            # Reflect u via sign * (operand - 2 * offset) - u (identical for
            # direct and frame-absorbed inverse); negate jumps at base - p.
            base = self.sign * (operand - 2 * self.offset) + 1
            if flip_frame:
                self.sign = -1 if self.sign == 1 else 1
                self.offset = operand - self.offset
            moved_left += sum(moved_deltas)
            moved_points = [base - p for p in reversed(moved_points)]
            moved_deltas = [-d for d in reversed(moved_deltas)]
        else:
            shift = -self.sign * operand if flip_frame else self.sign * operand
            if flip_frame:
                self.offset += operand
            moved_points = [p + shift for p in moved_points]

        self.left_value = moved_left + kept_left
        self.points, self.deltas = _merge_deltas(
            moved_points,
            moved_deltas,
            kept_points,
            kept_deltas,
        )

    def evaluate(self, y: int) -> int:
        """Evaluate the multiplicity distribution at integer y."""
        u = self.sign * (y - self.offset)
        return self.left_value + sum(self.deltas[: bisect_right(self.points, u)])


def count_preimages(instructions: Iterable[Instruction], target: int) -> int:
    """Count integer inputs that map to target after executing instructions.

    Tracks the forward multiplicity function w(y) = |{x in Z : P(x) = y}| as an
    eventually-constant step function over sorted jump coordinates.
    Unconditional instructions run in O(1) via a lazy affine coordinate frame,
    and each conditional instruction adds at most two breakpoints for O(n^2)
    worst-case time over n instructions.

    Args:
        instructions: Instructions to execute in order.
        target: Desired final accumulator value.

    Returns:
        Number of integer starting values that evaluate to target.
    """
    distribution = _StepFunction()
    for kind, operand, guard in instructions:
        if guard is None:
            distribution.apply_unconditional(kind, operand)
        else:
            cmp_op, bound = guard
            distribution.apply_conditional(kind, operand, cmp_op, bound)
    return distribution.evaluate(target)


def part_one(text: str) -> int:
    """Compute the location ID for item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Final accumulator value for item number 2026.
    """
    return run_program(parse_program(text), PI_ITEM_NUMBER)


def part_two(text: str) -> int:
    """Count location IDs that produce item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Count of integer inputs whose final accumulator value is 2026.
    """
    return count_preimages(parse_program(text), PI_ITEM_NUMBER)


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
