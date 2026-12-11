"""Advent of Code 2026 Day 11: Sprawling Warehouse."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

TARGET_ITEM = 2026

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
            and acc >= self.cond_value
        ):
            return acc
        if (
            self.cond_op == ">"
            and self.cond_value is not None
            and acc <= self.cond_value
        ):
            return acc
        return acc + self.value if self.op == "add" else self.value - acc


@dataclass(frozen=True, slots=True)
class Leaf:
    """Single non-empty closed integer interval [min_val, max_val]."""

    min_val: int
    max_val: int

    @property
    def count(self) -> int:
        """Return the number of integers in this interval."""
        return self.max_val - self.min_val + 1


@dataclass(frozen=True, slots=True)
class Union:
    """Disjoint ordered union of two interval sets (left.max < right.min)."""

    left: IntervalSet
    right: IntervalSet
    min_val: int
    max_val: int
    count: int


@dataclass(frozen=True, slots=True)
class Transform:
    """Lazy affine image {sign * x + offset : x in child} of a Union."""

    child: Union
    sign: Literal[1, -1]
    offset: int
    min_val: int
    max_val: int
    count: int


type IntervalSet = Leaf | Union | Transform


def make_union(
    left: IntervalSet | None, right: IntervalSet | None
) -> IntervalSet | None:
    """Combine two strictly ordered disjoint interval sets.

    Args:
        left: Interval set with all elements strictly less than right.
        right: Interval set with all elements strictly greater than left.

    Returns:
        Combined interval set, or None if both inputs are empty.
    """
    if left is None:
        return right
    if right is None:
        return left
    if (
        isinstance(left, Leaf)
        and isinstance(right, Leaf)
        and left.max_val + 1 == right.min_val
    ):
        return Leaf(left.min_val, right.max_val)
    return Union(
        left=left,
        right=right,
        min_val=left.min_val,
        max_val=right.max_val,
        count=left.count + right.count,
    )


def apply_affine(
    node: IntervalSet | None, sign: Literal[1, -1], offset: int
) -> IntervalSet | None:
    """Apply an affine map x -> sign * x + offset to an interval set in O(1).

    Composes consecutive transforms and evaluates directly on Leaf nodes so a
    Transform node only ever wraps a Union.

    Args:
        node: Input interval set, or None if empty.
        sign: Reflection factor (+1 for shift, -1 for reflection).
        offset: Additive offset.

    Returns:
        Transformed interval set, or None if the input is empty.
    """
    if node is None or (sign == 1 and offset == 0):
        return node
    if isinstance(node, Leaf):
        if sign == 1:
            return Leaf(node.min_val + offset, node.max_val + offset)
        return Leaf(offset - node.max_val, offset - node.min_val)

    if isinstance(node, Transform):
        new_sign: Literal[1, -1] = 1 if sign == node.sign else -1
        new_offset = sign * node.offset + offset
        if new_sign == 1 and new_offset == 0:
            return node.child
        child = node.child
    else:
        new_sign = sign
        new_offset = offset
        child = node

    if new_sign == 1:
        return Transform(
            child=child,
            sign=1,
            offset=new_offset,
            min_val=child.min_val + new_offset,
            max_val=child.max_val + new_offset,
            count=child.count,
        )
    return Transform(
        child=child,
        sign=-1,
        offset=new_offset,
        min_val=new_offset - child.max_val,
        max_val=new_offset - child.min_val,
        count=child.count,
    )


def clip_le(node: IntervalSet | None, bound: int) -> IntervalSet | None:
    """Intersect an interval set with (-inf, bound].

    Because Union children are strictly ordered, the bound can split at most
    one child, keeping each clip O(depth) regardless of total interval count.

    Args:
        node: Input interval set, or None if empty.
        bound: Inclusive upper bound.

    Returns:
        Subset of node with values <= bound, or None if empty.
    """
    if node is None or bound < node.min_val:
        return None
    if bound >= node.max_val:
        return node
    if isinstance(node, Leaf):
        return Leaf(node.min_val, bound)
    if isinstance(node, Transform):
        if node.sign == 1:
            return apply_affine(
                clip_le(node.child, bound - node.offset), 1, node.offset
            )
        return apply_affine(clip_ge(node.child, node.offset - bound), -1, node.offset)
    if bound < node.right.min_val:
        return clip_le(node.left, bound)
    return make_union(node.left, clip_le(node.right, bound))


def clip_ge(node: IntervalSet | None, bound: int) -> IntervalSet | None:
    """Intersect an interval set with [bound, +inf).

    Because Union children are strictly ordered, the bound can split at most
    one child, keeping each clip O(depth) regardless of total interval count.

    Args:
        node: Input interval set, or None if empty.
        bound: Inclusive lower bound.

    Returns:
        Subset of node with values >= bound, or None if empty.
    """
    if node is None or bound > node.max_val:
        return None
    if bound <= node.min_val:
        return node
    if isinstance(node, Leaf):
        return Leaf(bound, node.max_val)
    if isinstance(node, Transform):
        if node.sign == 1:
            return apply_affine(
                clip_ge(node.child, bound - node.offset), 1, node.offset
            )
        return apply_affine(clip_le(node.child, node.offset - bound), -1, node.offset)
    if bound > node.left.max_val:
        return clip_ge(node.right, bound)
    return make_union(clip_ge(node.left, bound), node.right)


def invert_instruction(
    node: IntervalSet | None, instruction: Instruction
) -> IntervalSet | None:
    """Compute the preimage of an interval set under one instruction.

    Args:
        node: Post-instruction accumulator value set.
        instruction: Instruction to invert.

    Returns:
        Pre-instruction accumulator value set, or None if empty.
    """
    if node is None:
        return None

    if instruction.op == "add":
        inv_sign: Literal[1, -1] = 1
        inv_offset = -instruction.value
    else:
        inv_sign = -1
        inv_offset = instruction.value

    if instruction.cond_op is None:
        return apply_affine(node, inv_sign, inv_offset)

    assert instruction.cond_value is not None
    y = instruction.cond_value
    inverted = apply_affine(node, inv_sign, inv_offset)

    if instruction.cond_op == "<":
        # Taken branch lies in (-inf, y - 1]; skipped lies in [y, +inf).
        taken = clip_le(inverted, y - 1)
        skipped = clip_ge(node, y)
        return make_union(taken, skipped)

    # Skipped branch lies in (-inf, y]; taken lies in [y + 1, +inf).
    skipped = clip_le(node, y)
    taken = clip_ge(inverted, y + 1)
    return make_union(skipped, taken)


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

        guard_op: Literal["<", ">"] | None = None
        guard_val: int | None = None
        if cond_op is not None and cond_val is not None:
            guard_op = "<" if cond_op == "<" else ">"
            guard_val = int(cond_val)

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


def count_preimages(instructions: list[Instruction], target: int) -> int:
    """Count initial accumulator values that yield a target output.

    Propagates the target set backwards through each instruction using a
    persistent interval DAG with lazy affine transforms, achieving O(N^2)
    worst-case time in the number of instructions N even when the preimage
    splits into exponentially many disjoint intervals.

    Args:
        instructions: Instructions in forward execution order.
        target: Desired final accumulator value.

    Returns:
        Number of integer inputs that evaluate to target.
    """
    preimages: IntervalSet | None = Leaf(target, target)
    for instruction in reversed(instructions):
        preimages = invert_instruction(preimages, instruction)
        if preimages is None:
            return 0
    return 0 if preimages is None else preimages.count


def part_one(text: str) -> int:
    """Compute the location ID for item 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Final accumulator value starting from 2026.
    """
    return run_program(parse_program(text), initial_acc=TARGET_ITEM)


def part_two(text: str) -> int:
    """Count all location IDs that produce item number 2026.

    Args:
        text: Raw puzzle input text.

    Returns:
        Number of integer inputs that evaluate to 2026.
    """
    return count_preimages(parse_program(text), target=TARGET_ITEM)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    puzzle_text = input_path.read_text(encoding="utf-8")
    print(f"Part 1: {part_one(puzzle_text)}")
    print(f"Part 2: {part_two(puzzle_text)}")
