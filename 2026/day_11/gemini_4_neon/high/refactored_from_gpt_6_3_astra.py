"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

from pathlib import Path
from typing import Literal, NamedTuple

TARGET_ITEM = 2026

type Operator = Literal["+", "-"]
type Comparison = Literal["", "<", ">"]


class _Instruction(NamedTuple):
    operator: Operator
    operand: int
    comparison: Comparison
    threshold: int


def _parse_instructions(text: str) -> list[_Instruction]:
    """Parse warehouse assembly lines into structured instructions.

    Args:
        text: Raw puzzle input containing one instruction per line.

    Returns:
        Instructions in execution order.

    Raises:
        ValueError: If a line contains an unexpected operator or comparison.
    """
    instructions: list[_Instruction] = []
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        _, _, left, raw_op, right, *condition = parts
        if raw_op == "+":
            operator: Operator = "+"
            operand = int(right)
        elif raw_op == "-":
            operator = "-"
            operand = int(left)
        else:
            raise ValueError(f"Unsupported operator: {raw_op!r}")

        if condition:
            _, _, raw_cmp, threshold = condition
            if raw_cmp == "<":
                comparison: Comparison = "<"
            elif raw_cmp == ">":
                comparison = ">"
            else:
                raise ValueError(f"Unsupported comparison: {raw_cmp!r}")
            instructions.append(
                _Instruction(operator, operand, comparison, int(threshold))
            )
        else:
            instructions.append(_Instruction(operator, operand, "", 0))
    return instructions


def _add_delta(deltas: dict[int, int], pos: int, amount: int) -> None:
    """Adjust the step jump at pos, pruning entries that cancel to zero."""
    updated = deltas.get(pos, 0) + amount
    if updated:
        deltas[pos] = updated
    else:
        deltas.pop(pos, None)


def _split_at(
    base: int,
    deltas: dict[int, int],
    cut: int,
) -> tuple[dict[int, int], dict[int, int]]:
    """Partition a step function into x < cut and x >= cut halves.

    The returned left half keeps baseline base and drops to zero at cut;
    the right half has baseline zero and rises to m(cut - 1) at cut.

    Args:
        base: Step function value as x approaches negative infinity.
        deltas: Mapping from breakpoint position to non-zero jump size.
        cut: Inclusive lower bound of the right half.

    Returns:
        A (left_deltas, right_deltas) pair for the two disjoint halves.
    """
    left_value = base
    left: dict[int, int] = {}
    right: dict[int, int] = {}
    for pos, delta in deltas.items():
        if pos < cut:
            left[pos] = delta
            left_value += delta
        else:
            right[pos] = delta
    if left_value:
        left[cut] = -left_value
        _add_delta(right, cut, left_value)
    return left, right


def part_one(text: str) -> int:
    """Run the warehouse program starting from item 2026.

    Args:
        text: Raw puzzle input containing one instruction per line.

    Returns:
        Final accumulator value after executing all instructions.
    """
    acc = TARGET_ITEM
    for inst in _parse_instructions(text):
        if inst.comparison == "<" and acc >= inst.threshold:
            continue
        if inst.comparison == ">" and acc <= inst.threshold:
            continue
        if inst.operator == "+":
            acc += inst.operand
        else:
            acc = inst.operand - acc
    return acc


def part_two(text: str) -> int:
    """Count starting location IDs that produce item 2026.

    Track the multiplicity distribution m(x) as a piecewise-constant step
    function (baseline at negative infinity plus sparse jump deltas) under a
    lazy affine coordinate transform acc = sign * x + offset.

    Args:
        text: Raw puzzle input containing one instruction per line.

    Returns:
        Number of integer location IDs whose final accumulator is 2026.
    """
    # Map stored coordinate x to accumulator acc = sign * x + offset.
    sign = 1
    offset = 0
    # Represent multiplicity as base + sum(delta for pos <= x).
    base = 1
    deltas: dict[int, int] = {}

    for inst in _parse_instructions(text):
        if not inst.comparison:
            # Fold unconditional affine updates in O(1) without touching deltas.
            if inst.operator == "+":
                offset += inst.operand
            else:
                sign = -sign
                offset = inst.operand - offset
            continue

        # Rewrite the condition on acc into a cut on stored coordinate x.
        apply_below = (inst.comparison == "<") == (sign == 1)
        threshold_x = sign * (inst.threshold - offset)
        cut = threshold_x if apply_below else threshold_x + 1

        left, right = _split_at(base, deltas, cut)
        if apply_below:
            active_base, active, stay_base, stay = base, left, 0, right
        else:
            active_base, active, stay_base, stay = 0, right, base, left

        # Transform the active half in x coordinates and merge into stay.
        if inst.operator == "+":
            shift = sign * inst.operand
            base = stay_base + active_base
            for pos, delta in active.items():
                _add_delta(stay, pos + shift, delta)
        else:
            # Reflect acc' = operand - acc as x' = reflect_sum - x; a jump
            # +d at p becomes -d at reflect_sum + 1 - p.
            reflect_sum = sign * (inst.operand - 2 * offset)
            base = stay_base + active_base + sum(active.values())
            for pos, delta in active.items():
                _add_delta(stay, reflect_sum + 1 - pos, -delta)
        deltas = stay

    target_x = sign * (TARGET_ITEM - offset)
    return base + sum(delta for pos, delta in deltas.items() if pos <= target_x)


if __name__ == "__main__":
    here = Path(__file__).resolve()
    input_path = here.with_name("input.txt")
    if not input_path.exists():
        input_path = here.parents[2] / "input.txt"
    program = input_path.read_text()
    print(part_one(program))
    print(part_two(program))
