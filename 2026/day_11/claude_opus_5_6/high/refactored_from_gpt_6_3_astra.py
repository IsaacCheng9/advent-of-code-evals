"""Solve Advent of Code 2026 Day 11."""

from collections.abc import Iterator
from math import inf
from pathlib import Path

ITEM = 2026

# Map each value where a step function changes to the size of that change.
type Steps = dict[int | float, int]


def _instructions(text: str) -> Iterator[tuple[str, int, str, int]]:
    """Yield each operator, operand, comparison and threshold in order.

    The comparison is empty for unconditional instructions.
    """
    for line in text.splitlines():
        _, _, left, operator, right, *condition = line.split()
        operand = int(right if operator == "+" else left)
        if condition:
            _, _, comparison, threshold = condition
            yield operator, operand, comparison, int(threshold)
        else:
            yield operator, operand, "", 0


def _split(steps: Steps, cut: int) -> tuple[Steps, Steps]:
    """Split a step function into its parts below and from the cut."""
    below = {value: step for value, step in steps.items() if value < cut}
    above = {value: step for value, step in steps.items() if value >= cut}
    # Drop the lower part to zero at the cut and start the upper part there.
    height = sum(below.values())
    below[cut] = -height
    above[cut] = above.get(cut, 0) + height
    return below, above


def _apply(steps: Steps, operator: str, operand: int) -> Steps:
    """Move a step function by applying an operation to its domain."""
    if operator == "+":
        return {value + operand: step for value, step in steps.items()}
    # Mirroring turns a rise at a value into a fall just after its image.
    return {operand - value + 1: -step for value, step in steps.items()}


def part_one(text: str) -> int:
    """Run the warehouse program with the accumulator set to the item."""
    acc = ITEM
    for operator, operand, comparison, threshold in _instructions(text):
        if comparison == "<" and acc >= threshold:
            continue
        if comparison == ">" and acc <= threshold:
            continue
        acc = acc + operand if operator == "+" else operand - acc
    return acc


def part_two(text: str) -> int:
    """Count the location IDs that produce the item.

    Track how many location IDs reach each accumulator value. This count is a
    step function of the value, so only the values where it changes matter.
    """
    # Every integer is initially reached by exactly one location ID.
    steps: Steps = {-inf: 1, inf: -1}
    for operator, operand, comparison, threshold in _instructions(text):
        if not comparison:
            steps = _apply(steps, operator, operand)
            continue

        if comparison == "<":
            running, skipping = _split(steps, threshold)
        else:
            skipping, running = _split(steps, threshold + 1)

        # Add the two counts together, discarding changes that cancel out.
        total = _apply(running, operator, operand)
        for value, step in skipping.items():
            total[value] = total.get(value, 0) + step
        steps = {value: step for value, step in total.items() if step}

    return sum(step for value, step in steps.items() if value <= ITEM)


if __name__ == "__main__":
    input_path = Path(__file__).resolve().parents[2] / "input.txt"
    program = input_path.read_text()
    print(part_one(program))
    print(part_two(program))
