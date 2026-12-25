"""Solve Advent of Code 2026 Day 11: Sprawling Warehouse."""

from pathlib import Path
from typing import Literal, NamedTuple

ITEM_NUMBER = 2026

type Comparison = Literal["<", ">"]
type Delta = tuple[int, int]


class Instruction(NamedTuple):
    """Represent `acc = sign * acc + offset` with an optional condition."""

    sign: Literal[1, -1]
    offset: int
    comparison: Comparison | None = None
    threshold: int = 0

    def run(self, acc: int) -> int:
        """Apply this instruction to an accumulator value.

        Args:
            acc: Current accumulator value.

        Returns:
            Updated accumulator value after executing the instruction.
        """
        if self.comparison == "<" and acc >= self.threshold:
            return acc
        if self.comparison == ">" and acc <= self.threshold:
            return acc
        return self.sign * acc + self.offset


def parse_program(text: str) -> list[Instruction]:
    """Parse one instruction per non-empty line.

    Args:
        text: Raw puzzle input containing warehouse logistics instructions.

    Returns:
        List of parsed instructions in execution order.

    Raises:
        ValueError: If any non-empty line is not a valid instruction.
    """
    program: list[Instruction] = []
    for line in text.splitlines():
        tokens = line.split()
        if not tokens:
            continue

        match tokens[:5]:
            case ["acc", "=", "acc", "+", offset]:
                sign: Literal[1, -1] = 1
            case ["acc", "=", offset, "-", "acc"]:
                sign = -1
            case _:
                raise ValueError(f"Invalid instruction: {line!r}")

        match tokens[5:]:
            case []:
                program.append(Instruction(sign, int(offset)))
            case ["if", "acc", "<", threshold]:
                program.append(Instruction(sign, int(offset), "<", int(threshold)))
            case ["if", "acc", ">", threshold]:
                program.append(Instruction(sign, int(offset), ">", int(threshold)))
            case _:
                raise ValueError(f"Invalid instruction: {line!r}")
    return program


def split_deltas(
    deltas: list[Delta],
    cut: int,
) -> tuple[list[Delta], list[Delta]]:
    """Split a sorted step-change list into `< cut` and `>= cut` halves.

    Each entry `(pos, delta)` records a nonzero jump in the count function
    `g(x) = sum(d for p, d in deltas if p <= x)` with finite support.

    Args:
        deltas: Sorted `(position, delta)` pairs with zero total sum.
        cut: Boundary position dividing the two halves.

    Returns:
        Tuple `(left, right)` of sorted step-change lists representing
        `g(x) * [x < cut]` and `g(x) * [x >= cut]`.
    """
    left: list[Delta] = []
    running = 0
    idx = len(deltas)
    for i, (pos, delta) in enumerate(deltas):
        if pos >= cut:
            idx = i
            break
        left.append((pos, delta))
        running += delta
    if running:
        left.append((cut, -running))

    right: list[Delta] = []
    if idx < len(deltas) and deltas[idx][0] == cut:
        boundary_delta = running + deltas[idx][1]
        idx += 1
    else:
        boundary_delta = running
    if boundary_delta:
        right.append((cut, boundary_delta))
    right.extend(deltas[idx:])
    return left, right


def transform_deltas(
    deltas: list[Delta],
    sign: Literal[1, -1],
    offset: int,
) -> list[Delta]:
    """Shift or reflect a sorted step-change list while keeping sorted order.

    Args:
        deltas: Sorted `(position, delta)` pairs with zero total sum.
        sign: `1` for translation `acc + offset`, `-1` for `offset - acc`.
        offset: Constant integer offset of the affine map.

    Returns:
        Transformed `(position, delta)` list in ascending position order.
    """
    if sign == 1:
        return [(pos + offset, delta) for pos, delta in deltas]
    # Reflecting [a, b) maps it to [offset + 1 - b, offset + 1 - a), so
    # each jump flips sign and reverses order around offset + 1.
    pivot = offset + 1
    return [(pivot - pos, -delta) for pos, delta in reversed(deltas)]


def merge_deltas(first: list[Delta], second: list[Delta]) -> list[Delta]:
    """Sum two sorted step-change lists in linear time, dropping zero jumps.

    Args:
        first: First sorted `(position, delta)` list.
        second: Second sorted `(position, delta)` list.

    Returns:
        Sorted `(position, delta)` list for the pointwise sum of counts.
    """
    merged: list[Delta] = []
    i = j = 0
    len_first, len_second = len(first), len(second)
    while i < len_first and j < len_second:
        pos_a, delta_a = first[i]
        pos_b, delta_b = second[j]
        if pos_a < pos_b:
            merged.append((pos_a, delta_a))
            i += 1
        elif pos_b < pos_a:
            merged.append((pos_b, delta_b))
            j += 1
        else:
            combined = delta_a + delta_b
            if combined:
                merged.append((pos_a, combined))
            i += 1
            j += 1
    if i < len_first:
        merged.extend(first[i:])
    elif j < len_second:
        merged.extend(second[j:])
    return merged


def part_one(text: str) -> int:
    """Return the location ID reported for the item number of pi.

    Args:
        text: Raw puzzle input containing warehouse logistics instructions.

    Returns:
        Final accumulator value starting from `ITEM_NUMBER`.
    """
    acc = ITEM_NUMBER
    for instruction in parse_program(text):
        acc = instruction.run(acc)
    return acc


def part_two(text: str) -> int:
    """Count how many location IDs produce the item number of pi.

    Push all reachable starting location IDs forward at once, representing the
    piecewise-constant multiplicity function by its sorted nonzero step changes
    `(pos, delta)`. Each instruction splits at most one boundary, so the list
    stays linear in program length and each step runs in `O(k)` time.

    Args:
        text: Raw puzzle input containing warehouse logistics instructions.

    Returns:
        Number of integer location IDs that yield `ITEM_NUMBER`.
    """
    program = parse_program(text)
    # Each instruction changes abs(acc) by at most abs(offset), so no starting
    # value outside [-limit, limit] can ever reach ITEM_NUMBER.
    limit = abs(ITEM_NUMBER) + sum(abs(step.offset) for step in program)
    deltas: list[Delta] = [(-limit, 1), (limit + 1, -1)]

    for sign, offset, comparison, threshold in program:
        if comparison is None:
            deltas = transform_deltas(deltas, sign, offset)
            continue
        if comparison == "<":
            active, inactive = split_deltas(deltas, threshold)
        else:
            inactive, active = split_deltas(deltas, threshold + 1)
        if not active:
            continue
        transformed = transform_deltas(active, sign, offset)
        deltas = merge_deltas(inactive, transformed) if inactive else transformed

    return sum(delta for pos, delta in deltas if pos <= ITEM_NUMBER)


if __name__ == "__main__":
    input_path = Path(__file__).with_name("input.txt")
    if not input_path.exists():
        input_path = Path(__file__).parents[2] / "input.txt"
    puzzle_input = input_path.read_text()
    print(f"Part 1: {part_one(puzzle_input)}")
    print(f"Part 2: {part_two(puzzle_input)}")
